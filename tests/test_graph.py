import json

from conftest import FakeTeam
from langgraph.types import Command

from content_studio import config, runner

APPROVE = Command(resume={"action": "approve"})


def values(graph, thread="t"):
    return graph.get_state({"configurable": {"thread_id": thread}}).values


def test_fact_checker_sends_draft_back_and_only_bad_section_is_rewritten(studio, payload):
    team = FakeTeam(rejections=1)
    with studio(team)() as graph:
        review = runner.execute(graph, payload, "t")
        state = values(graph)
    assert review is not None and state["revision"] == 1 and state["open_issues"] == []
    assert team.calls == ["search", "researcher", "outliner", "writer", "writer", "fact_checker",
                          "writer", "fact_checker", "editor", "seo"]
    assert state["draft"][0]["markdown"] == "All teams in group 1 test [S1]."      # untouched
    assert state["draft"][1]["markdown"] == "About 25% of teams test [S2]."        # fixed


def test_no_loop_when_the_first_draft_passes(studio, payload):
    team = FakeTeam(rejections=0)
    with studio(team)() as graph:
        runner.execute(graph, payload, "t")
        assert values(graph)["revision"] == 0


def test_loop_stops_at_the_limit_and_editor_gets_the_open_issues(studio, payload):
    team = FakeTeam(rejections=99)
    with studio(team)() as graph:
        review = runner.execute(graph, payload, "t")
        assert values(graph)["revision"] == payload["max_revisions"]
    assert team.calls.count("fact_checker") == 3
    assert review["open_issues"]                                                  # the human sees them


def test_nothing_is_published_before_approval_and_state_survives_a_restart(studio, payload):
    open_graph = studio(FakeTeam())
    with open_graph() as graph:
        runner.execute(graph, payload, "t")
    assert not config.OUTPUT.exists()
    with open_graph() as graph:                                                   # new connection = new process
        assert runner.execute(graph, APPROVE, "t") is None
        state = values(graph)
    post = (config.ROOT / state["post_path"]).read_text()
    assert "All teams in group 1 test [[1]](https://example.org/1)." in post
    assert "2. [Page 2](https://example.org/2)" in post and "[S" not in post
    assert state["seo"]["slug"] == "how-teams-test"
    report = json.loads((config.RUNS / "t" / "report.json").read_text())
    assert [p["phase"] for p in report] == ["run", "resume"]


def test_reject_publishes_nothing(studio, payload):
    with studio(FakeTeam())() as graph:
        runner.execute(graph, payload, "t")
        assert runner.execute(graph, Command(resume={"action": "reject"}), "t") is None
    assert not config.OUTPUT.exists()


def test_human_feedback_goes_back_to_the_editor(studio, payload):
    team = FakeTeam()
    with studio(team)() as graph:
        runner.execute(graph, payload, "t")
        team.edits = ["## Part 1\n\nShorter text for teams that test [S1]."]
        review = runner.execute(graph, Command(resume={"action": "revise", "feedback": "shorter"}), "t")
        assert "Shorter text" in review["preview"]
        assert runner.execute(graph, APPROVE, "t") is None


BAD_EDIT = "## Part 1\n\nExactly 99% of all the teams test [S3]."
GOOD_EDIT = "## Part 1\n\nAll the teams in group 1 test [S1]."


def test_editor_retries_when_it_adds_numbers_or_sources(studio, payload):
    team = FakeTeam()
    team.edits = [BAD_EDIT, GOOD_EDIT]
    with studio(team)() as graph:
        runner.execute(graph, payload, "t")
        assert values(graph)["edited"] == GOOD_EDIT


def test_checked_draft_is_kept_if_every_edit_changes_facts(studio, payload):
    team = FakeTeam()
    team.edits = [BAD_EDIT] * 3
    with studio(team)() as graph:
        runner.execute(graph, payload, "t")
        assert "99" not in values(graph)["edited"] and "25% of teams" in values(graph)["edited"]


def test_researcher_drops_facts_with_invented_quotes(studio, payload):
    with studio(FakeTeam())() as graph:
        runner.execute(graph, payload, "t")
        state = values(graph)
    assert all(len(s["facts"]) == 1 for s in state["sources"])
    assert all(c["source_ids"] != ["S99"] for s in state["outline"]["sections"] for c in s["key_claims"])
