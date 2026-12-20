"""Structured outputs. Anthropic's JSON-schema mode guarantees the shape; the code checks the content."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Fact(BaseModel):
    fact: str = Field(description="One specific, checkable statement in your own words")
    quote: str = Field(description="Short passage copied verbatim from the page that proves it")


class SelectedSource(BaseModel):
    candidate: int = Field(description="Number of the candidate page")
    why: str = Field(description="Why this page is worth citing, in one sentence")
    facts: list[Fact]


class ResearchNotes(BaseModel):
    sources: list[SelectedSource]


class KeyClaim(BaseModel):
    claim: str
    source_ids: list[str] = Field(description="Source ids that support the claim, e.g. ['S1']")


class OutlineSection(BaseModel):
    heading: str
    purpose: str
    target_words: int
    key_claims: list[KeyClaim]


class Outline(BaseModel):
    working_title: str
    angle: str = Field(description="The single point the post makes")
    sections: list[OutlineSection]


class ClaimCheck(BaseModel):
    section: int = Field(description="Section number as shown in the draft, starting at 1")
    claim: str = Field(description="The claim, copied from the draft")
    source_ids: list[str] = Field(description="Sources the draft cites for it; empty if none")
    verdict: Literal["supported", "partially_supported", "unsupported", "uncited"]
    evidence_quote: str = Field(description="Verbatim passage from a source, or empty if there is none")
    problem: str = Field(description="What is wrong, or empty if supported")
    suggested_fix: str = Field(description="How the writer should fix it, or empty if supported")


class FactCheckReport(BaseModel):
    claims: list[ClaimCheck]


class SeoPack(BaseModel):
    title: str
    meta_description: str
    slug: str
    primary_keyword: str
    tags: list[str]
