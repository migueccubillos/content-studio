"""Checks llm.py against a local stand-in for the Anthropic API: request shape and response parsing."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from content_studio import llm
from content_studio.schemas import SeoPack

SEO = {"title": "t", "meta_description": "d", "slug": "s", "primary_keyword": "k", "tags": ["a"]}


@pytest.fixture
def api(monkeypatch):
    requests, replies = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            content, stop = replies.pop(0)
            body = json.dumps({"id": "msg_1", "type": "message", "role": "assistant", "model": requests[-1]["model"],
                               "content": content, "stop_reason": stop, "stop_sequence": None,
                               "usage": {"input_tokens": 1, "output_tokens": 1}}).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    yield requests, replies
    server.shutdown()


def test_structured_output_with_thinking_blocks(api):
    requests, replies = api
    replies.append(([{"type": "thinking", "thinking": "", "signature": "x"}, {"type": "text", "text": json.dumps(SEO)}], "end_turn"))
    assert llm.structured("seo", SeoPack, "hi").model_dump() == SEO
    sent = requests[0]
    assert sent["output_config"]["format"]["schema"]["additionalProperties"] is False
    assert "SEO specialist" in str(sent["system"]) and "temperature" not in sent


def test_web_search_hits_errors_and_pause_turn(api):
    requests, replies = api
    use = {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "q"}}
    ok = {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": [
        {"type": "web_search_result", "url": "https://a.com", "title": "A", "encrypted_content": "e", "page_age": None}]}
    error = {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1",
             "content": {"type": "web_search_tool_result_error", "error_code": "max_uses_exceeded"}}
    replies += [([use, ok], "pause_turn"), ([use, error, {"type": "text", "text": "done"}], "end_turn")]
    assert llm.web_search("researcher", "hi") == [{"url": "https://a.com", "title": "A", "rank": 1}]
    assert requests[0]["tools"][0]["type"] == "web_search_20250305"
    assert requests[1]["messages"][-1]["content"][1]["content"][0]["encrypted_content"] == "e"
