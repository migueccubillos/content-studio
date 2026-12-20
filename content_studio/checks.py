"""Deterministic checks. Anything that plain code can verify is not left to a model."""

from __future__ import annotations

import re
import unicodedata

CITE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def cited_ids(text: str) -> list[str]:
    """Source ids in order of first appearance."""
    ids = [i.strip() for group in CITE.findall(text) for i in group.split(",")]
    return list(dict.fromkeys(ids))


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[‘’‚′]", "'", text)
    text = re.sub(r"[“”„″]", '"', text)
    text = re.sub(r"[‐‑–—−]", "-", text)
    text = re.sub(r"[*_`#|]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote: str, text: str) -> bool:
    """True if every fragment of the quote (split on ellipses) is literally in the text."""
    haystack = normalise(text)
    fragments = [normalise(f).strip(" .,;:\"'") for f in re.split(r"\.{3}|…|\[\.\.\.\]", quote)]
    fragments = [f for f in fragments if f]
    return bool(fragments) and all(f in haystack for f in fragments)


def sentences(markdown: str) -> list[str]:
    body = "\n".join(line for line in markdown.splitlines() if not line.lstrip().startswith("#"))
    body = re.sub(r"([.!?])\s*((?:\[S\d+(?:\s*,\s*S\d+)*\]\s*)+)", r" \2\1 ", body)   # "x. [S1]" -> "x [S1]."
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}|\n(?=[-*] |\d+\. )", body) if s.strip()]


def numbers(text: str) -> set[str]:
    text = CITE.sub("", text)
    text = re.sub(r"(?m)^\s*\d+\.\s", "", text)       # ordered-list markers are not data
    return set(NUMBER.findall(text))


def citation_issues(section: int, markdown: str, valid_ids: set[str]) -> list[dict]:
    """Invented source ids, and sentences with hard numbers but no citation."""
    issues = []
    for bad in [i for i in cited_ids(markdown) if i not in valid_ids]:
        issues.append(_issue(section, f"Citation [{bad}]", "unsupported", f"{bad} does not exist in the corpus.",
                             "Cite a real source or remove the claim."))
    for s in sentences(markdown):
        has_data = any(len(re.sub(r"\D", "", n)) >= 2 for n in numbers(s)) or "%" in s
        if has_data and not CITE.search(s):
            issues.append(_issue(section, s, "uncited", "The sentence states a figure or date without a citation.",
                                 "Add the source that supports the figure, or remove the figure."))
    return issues


def _issue(section: int, claim: str, verdict: str, problem: str, fix: str) -> dict:
    return {"section": section, "claim": claim, "source_ids": [], "verdict": verdict, "evidence_quote": "",
            "problem": problem, "suggested_fix": fix, "by": "code"}


def word_count(markdown: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", CITE.sub("", markdown)))


def fact_violations(before: str, after: str) -> list[str]:
    """The editor may change style, never facts. Breaking these rules discards the edit."""
    out = []
    if new := set(cited_ids(after)) - set(cited_ids(before)):
        out.append(f"Citations that were not in the draft: {', '.join(sorted(new))}.")
    if cited_ids(before) and not cited_ids(after):
        out.append("All citations were removed. Keep the [S#] markers next to their claims.")
    if new := numbers(after) - numbers(before):
        out.append(f"Numbers that were not in the draft: {', '.join(sorted(new))}.")
    return out


def brief_violations(text: str, brief: dict) -> list[str]:
    """Length and structure. Worth a retry, but not a reason to discard the edit."""
    out = []
    words = word_count(text)
    if not brief["min_words"] <= words <= brief["max_words"]:
        out.append(f"Length is {words} words; the brief asks for {brief['min_words']}-{brief['max_words']}.")
    if not re.search(r"(?m)^## ", text):
        out.append("The '## ' section headings are missing.")
    return out


def seo_violations(seo: dict) -> list[str]:
    out = []
    if len(seo["title"]) > 60:
        out.append(f"Title has {len(seo['title'])} characters; the maximum is 60.")
    if not 110 <= len(seo["meta_description"]) <= 160:
        out.append(f"Meta description has {len(seo['meta_description'])} characters; use 110-160.")
    if not 3 <= len(seo["tags"]) <= 8:
        out.append("Use between 3 and 8 tags.")
    return out


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:75].rstrip("-") or "post"
