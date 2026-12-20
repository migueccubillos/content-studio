from content_studio import checks, research


def test_quote_matching_ignores_typography_but_not_content():
    page = "The “new” rule — in force since 2024 — covers all   students."
    assert checks.quote_found('the "new" rule - in force since 2024', page)
    assert checks.quote_found("The new rule ... covers all students", page.replace("“new”", "new"))
    assert not checks.quote_found("in force since 2025", page)
    assert not checks.quote_found("", page)


def test_figures_without_a_citation_are_flagged():
    text = "Costs rose 12% in 2025. Rent rose 8% [S1]. It was fast. Food rose 30%. [S2]"
    issues = checks.citation_issues(1, text, {"S1", "S2"})
    assert [i["claim"] for i in issues] == ["Costs rose 12% in 2025."]


def test_invented_source_is_flagged():
    assert checks.citation_issues(1, "It works [S9].", {"S1"})[0]["verdict"] == "unsupported"


def test_grouped_citations():
    assert checks.cited_ids("a [S2, S1] b [S2] c [S3]") == ["S2", "S1", "S3"]


def test_edit_rules():
    before = "## A\n\nIt grew 10% last year [S1]."
    assert checks.fact_violations(before, "## A\n\nLast year it grew 10% [S1].") == []
    assert len(checks.fact_violations(before, "It grew 20% last year [S2].")) == 2
    assert len(checks.fact_violations(before, "It grew.")) == 1
    assert len(checks.brief_violations("too short", {"min_words": 3, "max_words": 10})) == 2


def test_dedupe_limits_each_domain():
    hits = [{"url": f"https://www.a.com/{i}"} for i in range(5)] + [{"url": "https://b.com/x#top"}, {"url": "https://b.com/x/"}]
    assert [h["url"] for h in research.dedupe(hits)] == [
        "https://www.a.com/0", "https://www.a.com/1", "https://www.a.com/2", "https://b.com/x"]


def test_every_search_gets_a_turn():
    hits = [{"url": f"https://first{i}.com", "rank": i} for i in (1, 2, 3)] + [{"url": "https://official.gov", "rank": 1}]
    assert [h["url"] for h in research.dedupe(hits)][:2] == ["https://first1.com", "https://official.gov"]
