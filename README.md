# Content Studio: a multi-agent blog pipeline with a fact-checking loop

One topic goes in, a publishable Markdown post with inline citations comes out. Six agents share one state, the fact-checker can send the draft back to the writer, and nothing is published until a person approves it.

- **Orchestration:** LangGraph
- **LLM:** Claude (Anthropic), with a different model per role
- **Research:** Anthropic web search, then the pages themselves are downloaded and read
- **Observability:** LangSmith traces, plus a readable report per run in `runs/`

## Architecture

```mermaid
flowchart TD
    T([Topic + brief]) --> R["1. Researcher<br/>web search, page download, verified quotes"]
    R -- sources --> O["2. Outliner<br/>sections + key claims with source ids"]
    O -- outline --> W["3. Writer<br/>one section at a time"]
    W -- draft --> F{"4. Fact-checker<br/>claim by claim, against the page text"}
    F -- "problems found (max. 2 revisions)" --> W
    F -- "passed, or limit reached" --> E["5. Editor<br/>style + length, no new facts"]
    E -- edited post --> S["6. SEO<br/>title, description, tags, slug"]
    S --> H{"Human approval<br/>(graph is paused)"}
    H -- approve --> P["Publisher<br/>output/slug.md"]
    H -- revise + feedback --> E
    H -- reject --> X([Discarded])
```

| File | Purpose |
|---|---|
| `content_studio/graph.py` | Nodes and edges, including both loops |
| `content_studio/state.py` | The shared state |
| `content_studio/agents.py` | One function per agent |
| `content_studio/prompts/*.md` | One system prompt per agent |
| `content_studio/checks.py` | Checks done by plain code: quotes, citations, figures, length |
| `content_studio/research.py` | Page download and text extraction |
| `content_studio/llm.py` | Claude calls: text, structured output, web search |
| `content_studio/runner.py` | Runs, pauses and resumes the graph; saves reports and trace links |
| `tests/` | Offline tests, no API key needed |

### Shared state

| Key | Written by | Read by |
|---|---|---|
| `sources` (research corpus: page text, facts, quotes) | Researcher | Outliner, Writer, Fact-checker, Publisher |
| `outline` | Outliner | Writer |
| `draft`, `revision` | Writer | Fact-checker, Editor |
| `open_issues` | Fact-checker | Writer, Editor, the human |
| `review_notes` (append-only log) | Every agent | Run report, the human |
| `edited` | Editor | SEO, Publisher |
| `seo` | SEO | Publisher |
| `decision`, `human_feedback` | The human | Graph routing, Editor |
| `final_post` | Publisher | Output file |

### Why LangGraph and not n8n

The hard part of this pipeline is control flow: a loop with a limit, a pause that can last hours, and state that six agents read and write. LangGraph has these as primitives (conditional edges, `interrupt`, checkpointer). Everything is also plain Python, so the loop can be tested offline and reviewed in Git. n8n would be the better choice if the work were mostly connecting services (CMS, Slack, email) or if non-programmers had to edit the flow.

### Models per role

| Role | Model | Reason |
|---|---|---|
| Researcher | `claude-haiku-5-5` | Reads a lot of text and only extracts. The cheapest model is enough because code verifies its quotes. |
| Outliner | `claude-sonnet-5-5` | Needs judgement about structure, but the input is short. |
| Writer | `claude-sonnet-5-5` | Good prose at a reasonable price; it is called once per section. |
| Fact-checker | `claude-opus-5-5` | The most demanding reasoning. It is also a different model from the writer, so it is less likely to share its blind spots. |
| Editor | `claude-sonnet-5-5` | Same writing quality as the writer, with a different prompt. |
| SEO | `claude-haiku-5-5` | Short, well-defined output. |

Any of them can be changed with an environment variable, for example `MODEL_WRITER=claude-opus-5-5`.

### How the fact-checking works

1. **The researcher cannot invent evidence.** Every fact must come with a verbatim quote, and code looks for that quote in the downloaded page. If it is not there, the fact is dropped.
2. **The fact-checker reads the pages, not the researcher's summary.** It gives each claim a verdict: supported, partially supported, unsupported or uncited.
3. **The fact-checker is checked too.** A "supported" verdict whose evidence quote is not in the cited source is changed to "unsupported" by code. Code also flags figures without a citation and source ids that do not exist.
4. **The loop is selective.** Only the sections with problems are rewritten and checked again, at most `--max-revisions` times (default 2). If problems remain, the editor is told to remove those claims, and the human sees the list at the approval gate.
5. **The editor cannot add facts.** Code compares its version with the draft and rejects new numbers or new citations. If every attempt breaks this rule, the checked draft is kept.

## Setup

Python 3.11+.

```bash
git clone https://github.com/migueccubillos/content-studio.git && cd content-studio
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # add your Anthropic and LangSmith keys
python -m pytest -q                                    # offline, no keys needed
```

## Usage

```bash
python -m content_studio run "Your topic"              # asks for approval in the terminal
python -m content_studio run "Your topic" --audience "first-year students" --min-words 600 --max-words 900

# Stop at the gate, read runs/<thread>/review.md, and decide later
python -m content_studio run "Your topic" --thread demo --no-prompt
python -m content_studio resume demo --revise "Make the opening shorter"
python -m content_studio resume demo --approve
```

`--share` creates public LangSmith links. The same commands can run on GitHub: **Actions → content-studio → Run workflow**, with `ANTHROPIC_API_KEY` and `LANGSMITH_API_KEY` stored as repository secrets.

Each run writes:
- `output/<slug>.md`: the approved post
- `runs/<thread>/report.md`: what each agent did, the problems the fact-checker found, tokens per model and the trace link (`report.json` has every claim and verdict)

<!-- RUN_SECTION -->

## Limitations

- The pipeline proves that a claim matches its source, not that the source is right.
- After the editor, only figures and citations are re-checked (by code). A subtle change of meaning without a new number could pass; the human gate is the last control.
- Pages that need JavaScript, PDFs and sites that block bots are skipped.
- Only the first 9,000 characters of each page are used.
