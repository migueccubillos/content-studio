"""Runs the graph, pauses for the human, and records each run (events, token usage, trace links)."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import langsmith
from langchain_core.callbacks import get_usage_metadata_callback
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from content_studio import config
from content_studio.graph import build_graph


@contextmanager
def open_graph(db: Path = config.STATE_DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db, check_same_thread=False)
    try:
        yield build_graph(SqliteSaver(connection))
    finally:
        connection.close()


def tracing_enabled() -> bool:
    return os.getenv("LANGSMITH_TRACING", "").lower() == "true" and bool(os.getenv("LANGSMITH_API_KEY"))


def execute(graph, payload, thread: str, share: bool = False) -> dict:
    """Run until the graph ends or pauses. Returns the pending review, or None if the run finished."""
    phase = "resume" if isinstance(payload, Command) else "run"
    started, last = datetime.now(timezone.utc), time.perf_counter()
    events, review, trace_url = [], None, None
    cfg = {"configurable": {"thread_id": thread}, "recursion_limit": 60, "run_name": "content-studio graph"}

    with langsmith.trace("content-studio", run_type="chain", tags=["content-studio", phase],
                         inputs={"thread": thread, "payload": str(payload)},
                         metadata={"thread_id": thread, "phase": phase}) as root, \
            get_usage_metadata_callback() as usage:
        for update in graph.stream(payload, cfg, stream_mode="updates"):
            for node, change in update.items():
                if node == "__interrupt__":
                    review = change[0].value
                    continue
                now = time.perf_counter()
                for n in (change or {}).get("review_notes", []):
                    events.append({"node": node, "seconds": round(now - last, 1), **n})
                    print(f"[{now - last:6.1f}s] {n['agent']}: {n['summary']}", flush=True)
                last = now
        root.end(outputs={"status": "waiting_for_human" if review else "finished",
                          "events": [f"{e['agent']}: {e['summary']}" for e in events]})

    if tracing_enabled():
        trace_url = trace_link(root.id, share)
        print(f"LangSmith trace: {trace_url}")
    save_phase(thread, {"phase": phase, "started": started.isoformat(timespec="seconds"),
                        "seconds": round(sum(e["seconds"] for e in events), 1), "trace_url": trace_url,
                        "models": {r: config.model_for(r) for r in config.DEFAULT_MODELS},
                        "usage": {m: {k: u[k] for k in ("input_tokens", "output_tokens")}
                                  for m, u in usage.usage_metadata.items()}, "events": events})
    return review


def trace_link(run_id, share: bool) -> str | None:
    """Private link by default. --share creates a public one, readable without a LangSmith account."""
    client = langsmith.Client()
    client.flush()
    for wait in (2, 4, 8, 16, 0):                     # the trace can take a few seconds to be queryable
        try:
            return client.share_run(run_id) if share else client.read_run(run_id).url
        except Exception as e:
            error = e
            time.sleep(wait)
    print(f"Could not get the trace link: {error}")
    return None


def run_dir(thread: str) -> Path:
    path = config.RUNS / thread
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_phase(thread: str, phase: dict) -> None:
    """runs/<thread>/report.json keeps everything; report.md is the readable version."""
    folder = run_dir(thread)
    file = folder / "report.json"
    phases = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    phases.append(phase)
    file.write_text(json.dumps(phases, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [f"# Run `{thread}`", ""]
    for p in phases:
        md += [f"## {p['phase'].capitalize()}: {p['started']}", "",
               f"LangSmith trace: {p['trace_url'] or 'tracing was off'}", "",
               "| Agent | Seconds | What happened |", "|---|---:|---|"]
        md += [f"| {e['agent']} | {e['seconds']} | {e['summary'].replace('|', '/')} |" for e in p["events"]]
        md += ["", "| Model | Input tokens | Output tokens |", "|---|---:|---:|"]
        md += [f"| `{m}` | {u['input_tokens']:,} | {u['output_tokens']:,} |" for m, u in p["usage"].items()]
        md.append("")
        for e in p["events"]:
            if e["agent"] == "fact_checker" and e.get("issues"):
                md += [f"### Problems found by the fact-checker ({e['summary'].split(':')[0]})", ""]
                md += [f"- **{i['verdict']}** (section {i['section']}, found by {i['by']}): \"{i['claim']}\"  \n"
                       f"  {i['problem']}" for i in e["issues"]]
                md.append("")
    (folder / "report.md").write_text("\n".join(md), encoding="utf-8")


def save_review(thread: str, review: dict) -> Path:
    path = run_dir(thread) / "review.md"
    issues = "\n".join(f"- {i['claim']}: {i['problem']}" for i in review["open_issues"]) or "None."
    path.write_text(f"<!-- Waiting for approval. Claims the fact-checker could not clear:\n{issues}\n-->\n\n"
                    f"{review['preview']}", encoding="utf-8")
    return path
