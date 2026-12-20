"""The agents. Each one is a LangGraph node: it receives the shared state and returns its own keys."""

from __future__ import annotations

from datetime import date

from langgraph.types import interrupt

from content_studio import checks, config, llm, publish, research
from content_studio.schemas import FactCheckReport, Outline, ResearchNotes, SeoPack
from content_studio.state import StudioState


# ------------------------------------------------------------------ shared formatting
def brief_text(state: StudioState) -> str:
    b = state["brief"]
    return (f"Topic: {state['topic']}\nAudience: {b['audience']}\nTone: {b['tone']}\n"
            f"Length: {b['min_words']}-{b['max_words']} words\nToday: {date.today().isoformat()}")


def facts_text(sources: list[dict]) -> str:
    return "\n\n".join(
        f"[{s['id']}] {s['title']} ({s['url']})\n" + "\n".join(f'- {f["fact"]} | quote: "{f["quote"]}"' for f in s["facts"])
        for s in sources)


def sources_full_text(sources: list[dict]) -> str:
    return "\n\n".join(f'<source id="{s["id"]}" url="{s["url"]}" title="{s["title"]}">\n{s["text"]}\n</source>'
                       for s in sources)


def draft_text(draft: list[dict]) -> str:
    return "\n\n".join(f"## {s['heading']}\n\n{s['markdown']}" for s in draft)


def note(agent: str, summary: str, **details) -> dict:
    return {"agent": agent, "summary": summary, **details}


# ------------------------------------------------------------------ 1. researcher
def researcher(state: StudioState) -> dict:
    hits = llm.web_search("researcher", f"TASK: SEARCH\n\n{brief_text(state)}")
    pages = research.download(hits)
    if len(pages) < config.MIN_SOURCES:
        raise RuntimeError(f"Only {len(pages)} readable pages found for this topic (need {config.MIN_SOURCES}). "
                           "Try a broader topic.")

    listing = "\n\n".join(f'<candidate number="{i}" url="{p["url"]}" title="{p["title"]}">\n{p["text"]}\n</candidate>'
                          for i, p in enumerate(pages, 1))
    notes = llm.structured("researcher", ResearchNotes,
                           f"TASK: SELECT AND EXTRACT\n\n{brief_text(state)}\n\nSelect {config.MIN_SOURCES} to "
                           f"{config.MAX_SOURCES} pages.\n\n{listing}")

    sources, dropped, used = [], 0, set()
    for pick in notes.sources[: config.MAX_SOURCES]:
        if not 1 <= pick.candidate <= len(pages) or pick.candidate in used:
            continue
        used.add(pick.candidate)
        page = pages[pick.candidate - 1]
        facts = [f.model_dump() for f in pick.facts if checks.quote_found(f.quote, page["text"])]
        dropped += len(pick.facts) - len(facts)
        if facts:
            sources.append({"id": f"S{len(sources) + 1}", **page, "why": pick.why, "facts": facts})
    if len(sources) < config.MIN_SOURCES:
        raise RuntimeError(f"Only {len(sources)} sources had verifiable quotes (need {config.MIN_SOURCES}).")

    summary = (f"{len(hits)} search hits, {len(pages)} pages read, {len(sources)} sources kept, "
               f"{dropped} facts dropped because their quote was not on the page")
    return {"sources": sources, "revision": 0, "review_notes": [note("researcher", summary)]}


# ------------------------------------------------------------------ 2. outliner
def outliner(state: StudioState) -> dict:
    outline = llm.structured("outliner", Outline, f"{brief_text(state)}\n\nResearch facts:\n{facts_text(state['sources'])}")
    valid = {s["id"] for s in state["sources"]}
    data = outline.model_dump()
    removed = 0
    for section in data["sections"]:
        for claim in section["key_claims"]:
            claim["source_ids"] = [i for i in claim["source_ids"] if i in valid]
        kept = [c for c in section["key_claims"] if c["source_ids"]]
        removed += len(section["key_claims"]) - len(kept)
        section["key_claims"] = kept
    summary = f"{len(data['sections'])} sections planned, {removed} key claims removed for having no valid source"
    return {"outline": data, "review_notes": [note("outliner", summary)]}


# ------------------------------------------------------------------ 3. writer
def writer(state: StudioState) -> dict:
    """First pass: write every section. After a fact-check: rewrite only the sections with problems."""
    outline, sources = state["outline"], state["sources"]
    issues = state.get("open_issues") or []
    revising = bool(issues)
    draft = [dict(s) for s in state["draft"]] if revising else []
    targets = sorted({i["section"] for i in issues}) if revising else range(1, len(outline["sections"]) + 1)

    for n in targets:
        plan = outline["sections"][n - 1]
        claims = "\n".join(f"- {c['claim']} [{', '.join(c['source_ids'])}]" for c in plan["key_claims"]) or "- (none)"
        parts = [brief_text(state), f"Angle of the post: {outline['angle']}",
                 "Full outline:\n" + "\n".join(f"{i}. {s['heading']}" for i, s in enumerate(outline["sections"], 1)),
                 f"Research facts:\n{facts_text(sources)}",
                 f"WRITE SECTION {n}: {plan['heading']}\nPurpose: {plan['purpose']}\n"
                 f"Target: about {plan['target_words']} words\nKey claims:\n{claims}"]
        if revising:
            problems = "\n".join(f"- [{i['verdict']}] \"{i['claim']}\"\n  Problem: {i['problem']}\n  Fix: {i['suggested_fix']}"
                                 for i in issues if i["section"] == n)
            parts.append(f"CURRENT VERSION OF THIS SECTION:\n{draft[n - 1]['markdown']}\n\n"
                         f"THE FACT-CHECKER REJECTED IT. Fix every problem and keep the rest:\n{problems}")
        elif draft:
            parts.append(f"ALREADY WRITTEN (do not repeat it):\n{draft_text(draft)}")
        markdown = strip_heading(llm.text("writer", "\n\n".join(parts)))
        section = {"heading": plan["heading"], "markdown": markdown}
        if revising:
            draft[n - 1] = section
        else:
            draft.append(section)

    revision = state.get("revision", 0) + (1 if revising else 0)
    summary = (f"revision {revision}: rewrote section(s) {', '.join(map(str, targets))}" if revising
               else f"first draft: {len(draft)} sections, {checks.word_count(draft_text(draft))} words")
    return {"draft": draft, "revision": revision, "review_notes": [note("writer", summary)]}


def strip_heading(markdown: str) -> str:
    """The heading comes from the outline, so a repeated one at the top of the section is removed."""
    lines = markdown.strip().splitlines()
    while lines and (lines[0].startswith("#") or not lines[0].strip()):
        lines.pop(0)
    return "\n".join(lines).strip()


# ------------------------------------------------------------------ 4. fact-checker
def fact_checker(state: StudioState) -> dict:
    """Check every claim against the downloaded pages. After a revision, only the rewritten sections."""
    draft, sources = state["draft"], state["sources"]
    previous = state.get("open_issues") or []
    to_check = sorted({i["section"] for i in previous}) or list(range(1, len(draft) + 1))
    by_id = {s["id"]: s for s in sources}

    body = "\n\n".join(f'<section number="{n}" heading="{draft[n - 1]["heading"]}">\n{draft[n - 1]["markdown"]}\n</section>'
                       for n in to_check)
    report = llm.structured("fact_checker", FactCheckReport,
                            f"Sources:\n{sources_full_text(sources)}\n\nDraft sections to verify:\n{body}")

    claims, issues = [], []
    for c in report.claims:
        item = {**c.model_dump(), "by": "model"}
        if item["section"] not in to_check:
            continue
        if item["verdict"] == "supported":
            pool = [by_id[i] for i in item["source_ids"] if i in by_id]
            if not any(checks.quote_found(item["evidence_quote"], s["text"]) for s in pool):
                item.update(verdict="unsupported", by="code",
                            problem="The evidence quoted for this claim is not in the cited source.",
                            suggested_fix="State only what the cited source says, cite the right source, or remove it.")
        claims.append(item)
        if item["verdict"] != "supported":
            issues.append(item)
    for n in to_check:
        flagged = {checks.normalise(i["claim"]) for i in issues if i["section"] == n}
        issues += [i for i in checks.citation_issues(n, draft[n - 1]["markdown"], set(by_id))
                   if checks.normalise(i["claim"]) not in flagged]

    will_loop = bool(issues) and state.get("revision", 0) < state["max_revisions"]
    outcome = "sent back to the writer" if will_loop else ("passed" if not issues else "revision limit reached, "
                                                          "open issues go to the editor for removal")
    summary = f"round {state.get('revision', 0) + 1}: {len(claims)} claims checked, {len(issues)} problem(s), {outcome}"
    return {"open_issues": issues, "review_notes": [note("fact_checker", summary, claims=claims, issues=issues)]}


def after_fact_check(state: StudioState) -> str:
    if state["open_issues"] and state.get("revision", 0) < state["max_revisions"]:
        return "writer"
    return "editor"


# ------------------------------------------------------------------ 5. editor
def editor(state: StudioState) -> dict:
    """Polish style and length. Code rejects any edit that adds numbers or sources."""
    feedback = state.get("human_feedback") or ""
    before = state["edited"] if feedback and state.get("edited") else draft_text(state["draft"])
    parts = [brief_text(state), f"Draft ({checks.word_count(before)} words):\n\n{before}"]
    if state.get("open_issues") and not feedback:     # on a human revision they were already handled
        parts.append("UNRESOLVED CLAIMS. Delete them or reduce them to what is certain:\n"
                     + "\n".join(f'- "{i["claim"]}": {i["problem"]}' for i in state["open_issues"]))
    if feedback:
        parts.append(f"FEEDBACK FROM THE HUMAN REVIEWER. Apply it:\n{feedback}")

    best, problems, tries = before, None, 0            # if every edit breaks a fact rule, the draft survives
    for tries in range(1, config.EDITOR_ATTEMPTS + 1):
        edited = llm.text("editor", "\n\n".join(parts))
        broken_facts = checks.fact_violations(before, edited)
        off_brief = checks.brief_violations(edited, state["brief"])
        if not broken_facts and (problems is None or len(off_brief) < len(problems)):
            best, problems = edited, off_brief
        if not broken_facts and not off_brief:
            break
        parts.append(f"YOUR ATTEMPT {tries}:\n\n{edited}\n\nIT WAS REJECTED. Fix this and return the full post:\n"
                     + "\n".join(f"- {v}" for v in broken_facts + off_brief))
    summary = f"{checks.word_count(before)} to {checks.word_count(best)} words in {tries} attempt(s)"
    if problems is None:
        summary += ", every edit changed facts, so the checked draft was kept"
    elif problems:
        summary += f", unresolved: {' '.join(problems)}"
    return {"edited": best, "human_feedback": "", "review_notes": [note("editor", summary)]}


# ------------------------------------------------------------------ 6. SEO
def seo(state: StudioState) -> dict:
    prompt = f"{brief_text(state)}\n\nFinal post:\n\n{state['edited']}"
    for _ in range(config.SEO_ATTEMPTS):
        pack = llm.structured("seo", SeoPack, prompt).model_dump()
        violations = checks.seo_violations(pack)
        if not violations:
            break
        prompt += f"\n\nYour previous answer {pack} was rejected:\n" + "\n".join(f"- {v}" for v in violations)
    pack["slug"] = checks.slugify(pack["slug"] or pack["title"])
    summary = f"slug '{pack['slug']}'" + (f", unresolved: {' '.join(violations)}" if violations else "")
    return {"seo": pack, "review_notes": [note("seo", summary)]}


# ------------------------------------------------------------------ human gate + publisher
def human_approval(state: StudioState) -> dict:
    """Pause the graph until a person decides. The checkpointer keeps the state, even across processes."""
    answer = interrupt({"preview": publish.render(state), "open_issues": state["open_issues"],
                        "log": [f"{n['agent']}: {n['summary']}" for n in state["review_notes"]]})
    action, feedback = answer["action"], answer.get("feedback", "")
    summary = {"approve": "approved", "reject": "rejected", "revise": f"asked for changes: {feedback}"}[action]
    return {"decision": action, "human_feedback": feedback if action == "revise" else "",
            "review_notes": [note("human", summary)]}


def after_approval(state: StudioState) -> str:
    return {"approve": "publisher", "revise": "editor", "reject": "__end__"}[state["decision"]]


def publisher(state: StudioState) -> dict:
    post = publish.render(state)
    path = config.OUTPUT / f"{state['seo']['slug']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(post, encoding="utf-8")
    return {"final_post": post, "post_path": str(path.relative_to(config.ROOT)),
            "review_notes": [note("publisher", f"written to {path.relative_to(config.ROOT)}")]}
