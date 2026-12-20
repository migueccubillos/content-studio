"""Command line.

python -m content_studio run "topic"                        run; asks for approval in the terminal
python -m content_studio run "topic" --no-prompt            run and stop at the approval gate
python -m content_studio resume THREAD --approve            publish a paused post
python -m content_studio resume THREAD --revise "feedback"  send it back to the editor
python -m content_studio resume THREAD --reject             discard it
python -m content_studio diagram                            print the graph as Mermaid
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from langgraph.types import Command

from content_studio import config


def parse() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="content_studio", formatter_class=argparse.RawDescriptionHelpFormatter,
                                description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    b = config.DEFAULT_BRIEF

    r = sub.add_parser("run")
    r.add_argument("topic")
    r.add_argument("--audience", default=b["audience"])
    r.add_argument("--tone", default=b["tone"])
    r.add_argument("--min-words", type=int, default=b["min_words"])
    r.add_argument("--max-words", type=int, default=b["max_words"])
    r.add_argument("--max-revisions", type=int, default=2, help="times the fact-checker may send the draft back")
    r.add_argument("--thread", default=None, help="name of the run (default: timestamp)")
    r.add_argument("--no-prompt", action="store_true", help="stop at the approval gate instead of asking")
    r.add_argument("--share", action="store_true", help="create public LangSmith trace links")

    c = sub.add_parser("resume")
    c.add_argument("thread")
    group = c.add_mutually_exclusive_group(required=True)
    group.add_argument("--approve", action="store_true")
    group.add_argument("--reject", action="store_true")
    group.add_argument("--revise", metavar="FEEDBACK")
    c.add_argument("--share", action="store_true")

    sub.add_parser("diagram")
    a = p.parse_args()
    if a.command == "run":
        if not a.topic.strip():
            p.error("the topic is empty")
        if not 200 <= a.min_words < a.max_words:
            p.error("word limits must satisfy 200 <= min < max")
        if a.max_revisions < 1:
            p.error("--max-revisions must be at least 1")
    if a.command == "resume" and a.revise is not None and not a.revise.strip():
        p.error("--revise needs feedback for the editor")
    return a


def ask_human(preview_path) -> dict:
    print(f"\nRead the post: {preview_path}")
    while True:
        choice = input("[a]pprove, [r]evise or re[j]ect? ").strip().lower()
        if choice in ("a", "approve"):
            return {"action": "approve"}
        if choice in ("j", "reject"):
            return {"action": "reject"}
        if choice in ("r", "revise") and (feedback := input("What should change? ").strip()):
            return {"action": "revise", "feedback": feedback}


def main() -> None:
    load_dotenv(config.ROOT / ".env")
    a = parse()
    if a.command == "diagram":
        from content_studio.graph import build_graph
        print(build_graph().get_graph().draw_mermaid())
        return
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY first (see README).")

    from content_studio import runner
    if not runner.tracing_enabled():
        print("Warning: LangSmith tracing is off (set LANGSMITH_TRACING=true and LANGSMITH_API_KEY).")

    with runner.open_graph() as graph:
        if a.command == "run":
            thread = a.thread or datetime.now().strftime("%Y%m%d-%H%M%S")
            if graph.get_state({"configurable": {"thread_id": thread}}).values:
                sys.exit(f"Run '{thread}' already exists. Choose another --thread.")
            payload = {"topic": a.topic.strip(), "max_revisions": a.max_revisions,
                       "brief": {"audience": a.audience, "tone": a.tone,
                                 "min_words": a.min_words, "max_words": a.max_words}}
            interactive = not a.no_prompt and sys.stdin.isatty()
        else:
            thread, interactive = a.thread, False
            if not graph.get_state({"configurable": {"thread_id": thread}}).next:
                sys.exit(f"Run '{thread}' is not waiting for approval.")
            action = "approve" if a.approve else "reject" if a.reject else "revise"
            payload = Command(resume={"action": action, "feedback": a.revise or ""})

        try:
            while review := runner.execute(graph, payload, thread, a.share):
                path = runner.save_review(thread, review).relative_to(config.ROOT)
                if not interactive:
                    print(f"\nPaused for human approval. Read {path}, then run:\n"
                          f"  python -m content_studio resume {thread} --approve")
                    return
                payload = Command(resume=ask_human(path))
        except RuntimeError as e:                     # e.g. the researcher found too few usable sources
            sys.exit(f"Run stopped: {e}")

        final = graph.get_state({"configurable": {"thread_id": thread}}).values
        print(f"\nPublished: {final['post_path']}" if final.get("post_path") else "\nRejected. Nothing was published.")


if __name__ == "__main__":
    main()
