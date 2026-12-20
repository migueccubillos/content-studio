"""The orchestration graph: who runs after whom, and where it can go back."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from content_studio import agents
from content_studio.state import StudioState


def build_graph(checkpointer=None):
    g = StateGraph(StudioState)
    for node in (agents.researcher, agents.outliner, agents.writer, agents.fact_checker,
                 agents.editor, agents.seo, agents.human_approval, agents.publisher):
        g.add_node(node.__name__, node)

    g.add_edge(START, "researcher")
    g.add_edge("researcher", "outliner")
    g.add_edge("outliner", "writer")
    g.add_edge("writer", "fact_checker")
    g.add_conditional_edges("fact_checker", agents.after_fact_check, ["writer", "editor"])   # the revision loop
    g.add_edge("editor", "seo")
    g.add_edge("seo", "human_approval")
    g.add_conditional_edges("human_approval", agents.after_approval, ["publisher", "editor", END])
    g.add_edge("publisher", END)
    return g.compile(checkpointer=checkpointer, name="content-studio")
