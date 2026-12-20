"""Turn the internal [S1] markers into numbered links and add front matter plus a source list."""

from __future__ import annotations

import json
from datetime import date

from content_studio import checks
from content_studio.state import StudioState


def render(state: StudioState) -> str:
    seo, body = state["seo"], state["edited"].strip()
    by_id = {s["id"]: s for s in state["sources"]}
    order = {sid: n for n, sid in enumerate((i for i in checks.cited_ids(body) if i in by_id), 1)}

    def link(match) -> str:
        ids = [i.strip() for i in match.group(1).split(",")]
        return "".join(f"[[{order[i]}]]({by_id[i]['url']})" for i in ids if i in order)

    front = {"title": seo["title"], "description": seo["meta_description"], "slug": seo["slug"],
             "keyword": seo["primary_keyword"], "tags": seo["tags"], "date": date.today().isoformat()}
    lines = ["---", *(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in front.items()), "---", "",
             f"# {seo['title']}", "", checks.CITE.sub(link, body), "", "## Sources", ""]
    lines += [f"{n}. [{by_id[i]['title'] or by_id[i]['url']}]({by_id[i]['url']})" for i, n in order.items()]
    return "\n".join(lines) + "\n"
