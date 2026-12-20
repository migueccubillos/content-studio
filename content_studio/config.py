"""Models per role and run limits. Every model can be overridden with an env var, e.g. MODEL_WRITER."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = Path(__file__).resolve().parent / "prompts"
OUTPUT = ROOT / "output"
RUNS = ROOT / "runs"
STATE_DB = ROOT / ".state" / "checkpoints.sqlite"

DEFAULT_MODELS = {
    "researcher": "claude-haiku-5-5",
    "outliner": "claude-sonnet-5-5",
    "writer": "claude-sonnet-5-5",
    "fact_checker": "claude-opus-5-5",  # a different model from the writer, on purpose
    "editor": "claude-sonnet-5-5",
    "seo": "claude-haiku-5-5",
}

MAX_TOKENS = 16_000          # includes thinking tokens on models that think by default
MAX_SEARCHES = 5             # web searches the researcher may run
MAX_CANDIDATES = 12          # pages downloaded after searching
MIN_SOURCES, MAX_SOURCES = 3, 8
SOURCE_CHARS = 9_000         # text kept per source; researcher and fact-checker see the same window
EDITOR_ATTEMPTS = 3
SEO_ATTEMPTS = 2

DEFAULT_BRIEF = {
    "audience": "curious non-experts who want a practical, honest explanation",
    "tone": "clear, direct, no hype",
    "min_words": 800,
    "max_words": 1200,
}


def model_for(role: str) -> str:
    return os.getenv(f"MODEL_{role.upper()}") or DEFAULT_MODELS[role]
