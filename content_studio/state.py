"""Shared state. Each agent reads what it needs and returns only the keys it owns."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class StudioState(TypedDict, total=False):
    # input
    topic: str
    brief: dict                                   # audience, tone, min_words, max_words
    max_revisions: int
    # researcher
    sources: list[dict]                           # the research corpus: id, url, title, text, facts
    # outliner
    outline: dict
    # writer
    draft: list[dict]                             # [{heading, markdown}], one item per section
    revision: int                                 # how many times the fact-checker sent it back
    # fact-checker
    open_issues: list[dict]                       # problems in the current draft
    review_notes: Annotated[list[dict], operator.add]   # append-only log from every reviewer
    # editor
    edited: str
    # seo
    seo: dict
    # human gate + publisher
    human_feedback: str
    decision: str                                 # approve | revise | reject
    final_post: str
    post_path: str
