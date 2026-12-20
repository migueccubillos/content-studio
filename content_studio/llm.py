"""Thin layer over ChatAnthropic. Tests replace these three functions, so agents stay free of API code."""

from __future__ import annotations

from typing import TypeVar

from langchain_anthropic import ChatAnthropic
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from content_studio import config

T = TypeVar("T", bound=BaseModel)


def _model(role: str) -> ChatAnthropic:
    return ChatAnthropic(model=config.model_for(role), max_tokens=config.MAX_TOKENS,
                         max_retries=4, timeout=600)


def _messages(role: str, user: str) -> list:
    system = (config.PROMPTS / f"{role}.md").read_text(encoding="utf-8")
    return [SystemMessage(system), HumanMessage(user)]


def _config(role: str) -> dict:
    return {"run_name": role, "tags": [role], "metadata": {"agent": role, "model": config.model_for(role)}}


def text(role: str, user: str) -> str:
    """Free-text completion with the role's system prompt."""
    return _model(role).invoke(_messages(role, user), _config(role)).text.strip()


def structured(role: str, schema: type[T], user: str) -> T:
    """Completion constrained to a JSON schema and validated by Pydantic. One retry if parsing fails."""
    chain = _model(role).with_structured_output(schema, method="json_schema")
    try:
        return chain.invoke(_messages(role, user), _config(role))
    except (OutputParserException, ValidationError):
        return chain.invoke(_messages(role, user), _config(role))


def web_search(role: str, user: str) -> list[dict]:
    """Let the model search with Anthropic's server-side tool. Returns [{url, title, rank}]."""
    tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": config.MAX_SEARCHES}
    llm = _model(role).bind_tools([tool])
    messages = _messages(role, user)
    hits: list[dict] = []
    for _ in range(3):                                # a long search turn can come back as "pause_turn"
        reply = llm.invoke(messages, {**_config(role), "run_name": f"{role}:web_search"})
        hits += extract_hits(reply)
        if reply.response_metadata.get("stop_reason") != "pause_turn":
            break
        messages.append(reply)
    return hits


def extract_hits(reply: AIMessage) -> list[dict]:
    hits = []
    for block in reply.content if isinstance(reply.content, list) else []:
        if block.get("type") != "web_search_tool_result":
            continue
        results = block.get("content")
        if isinstance(results, dict):                 # the API reports search errors with HTTP 200
            print(f"  web search error: {results.get('error_code')}")
            continue
        hits += [{"url": r["url"], "title": r.get("title", ""), "rank": rank}
                 for rank, r in enumerate(results or [], 1) if r.get("url")]
    return hits
