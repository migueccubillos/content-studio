"""Offline tests: no API keys, no network. A scripted team of fake models drives the real graph."""

import os

os.environ["LANGSMITH_TRACING"] = "false"

import pytest

from content_studio import config, llm, research, runner
from content_studio.schemas import FactCheckReport, Outline, ResearchNotes, SeoPack

PAGES = [
    {"url": f"https://example.org/{i}", "title": f"Page {i}", "text": f"Intro {i}. The survey found that {i}5% of teams test. End."}
    for i in (1, 2, 3)
]


def check(section, claim, source, quote, verdict="supported", problem="", fix=""):
    return {"section": section, "claim": claim, "source_ids": [source], "verdict": verdict,
            "evidence_quote": quote, "problem": problem, "suggested_fix": fix}


class FakeTeam:
    """Records every call. The fact-checker rejects `rejections` drafts before accepting one."""

    def __init__(self, rejections=1):
        self.rejections, self.calls, self.edits = rejections, [], []

    def web_search(self, role, user):
        self.calls.append("search")
        return [{"url": p["url"], "title": p["title"]} for p in PAGES]

    def text(self, role, user):
        self.calls.append(role)
        if role == "writer":
            n = int(user.split("WRITE SECTION ")[1].split(":")[0])
            return f"About {n}5% of teams test [S{n}]." if "REJECTED" in user else f"All teams in group {n} test [S{n}]."
        if self.edits:
            return self.edits.pop(0)
        return user.split("words):\n\n", 1)[1].split("\n\nUNRESOLVED")[0].split("\n\nFEEDBACK")[0]

    def structured(self, role, schema, user):
        self.calls.append(role)
        if schema is ResearchNotes:
            good = [{"fact": f"{i}5% test", "quote": f"The survey found that {i}5% of teams test"} for i in (1, 2, 3)]
            bad = {"fact": "invented", "quote": "this sentence is not on the page"}
            return schema(sources=[{"candidate": i, "why": "x", "facts": [good[i - 1], bad]} for i in (1, 2, 3)])
        if schema is Outline:
            return schema(working_title="T", angle="A", sections=[
                {"heading": f"Part {i}", "purpose": "p", "target_words": 50,
                 "key_claims": [{"claim": "c", "source_ids": [f"S{i}"]}, {"claim": "no source", "source_ids": ["S99"]}]}
                for i in (1, 2)])
        if schema is FactCheckReport:
            if self.rejections > 0:
                self.rejections -= 1
                return schema(claims=[
                    check(1, "About 15% of teams test", "S1", "15% of teams test"),
                    check(2, "All teams in group 2 test", "S2", "25% of teams test", "partially_supported",
                          "The source says 25%, not all.", "Use 25%.")])
            return schema(claims=[check(2, "About 25% of teams test", "S2", "25% of teams test")])
        assert schema is SeoPack
        return schema(title="How teams test", meta_description="m" * 120, slug="How Teams Test!",
                      primary_keyword="testing", tags=["a", "b", "c"])


@pytest.fixture
def studio(monkeypatch, tmp_path):
    """Returns start(team) -> graph; files go to a temporary folder."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "OUTPUT", tmp_path / "output")
    monkeypatch.setattr(config, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(research, "fetch", lambda hit: next(dict(p) for p in PAGES if p["url"] == hit["url"]))

    def use(team):
        for name in ("web_search", "text", "structured"):
            monkeypatch.setattr(llm, name, getattr(team, name))
        return lambda: runner.open_graph(tmp_path / "state.sqlite")

    return use


@pytest.fixture
def payload():
    return {"topic": "testing", "max_revisions": 2,
            "brief": {"audience": "devs", "tone": "plain", "min_words": 5, "max_words": 60}}
