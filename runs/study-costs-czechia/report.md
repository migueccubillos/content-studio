# Run `study-costs-czechia`

## Run: 2026-12-20T15:38:55+00:00

LangSmith trace: https://smith.langchain.com/public/73605120-efc4-4dd3-bbb5-12b73107cc9a/r

| Agent | Seconds | What happened |
|---|---:|---|
| researcher | 23.1 | 36 search hits, 12 pages read, 5 sources kept, 0 facts dropped because their quote was not on the page |
| outliner | 14.9 | 5 sections planned, 0 key claims removed for having no valid source |
| writer | 29.3 | first draft: 5 sections, 1080 words |
| fact_checker | 48.4 | round 1: 26 claims checked, 6 problem(s), sent back to the writer |
| writer | 24.0 | revision 1: rewrote section(s) 3, 4, 5 |
| fact_checker | 34.3 | round 2: 22 claims checked, 4 problem(s), sent back to the writer |
| writer | 16.8 | revision 2: rewrote section(s) 4, 5 |
| fact_checker | 21.9 | round 3: 14 claims checked, 1 problem(s), revision limit reached, open issues go to the editor for removal |
| editor | 14.7 | 1119 to 1068 words in 1 attempt(s) |
| seo | 6.9 | slug 'czech-republic-study-costs-non-eu-students' |

| Model | Input tokens | Output tokens |
|---|---:|---:|
| `claude-haiku-5-5` | 76,644 | 6,697 |
| `claude-sonnet-5-5` | 41,150 | 13,707 |
| `claude-opus-5-5` | 52,238 | 14,502 |

### Problems found by the fact-checker (round 1)

- **uncited** (section 3, found by model): "That is comparable to a year or two of fees on the English-taught route, so the language year is where the "free" degree has its price."  
  The comparison has no citation, and S1's 'one or two years of that tuition' comparison refers to an extra year of living costs, not the preparatory course fee.
- **uncited** (section 3, found by model): "A single extra semester, or even a few extra weeks that start a new half-year, would trigger that charge."  
  Uncited, and misleading next to 'on time': per S1 the free period is the standard length plus one year, so an extra semester beyond the standard length does not trigger the fee; only time beyond that extra year does, and the rector may reduce or waive it.
- **unsupported** (section 4, found by model): "That may help with day-to-day costs, but nothing in these sources says how much it would bring in."  
  This misstates the sources: S4 gives student pay of CZK 130–200/hour, about CZK 11,000–17,000/month gross at 20 hours a week, and S1 gives similar wage figures.
- **partially_supported** (section 5, found by model): "If you start from zero, plan for the longer end of the 12 to 18 months [S3]."  
  S3 gives 12–18 months only for non-Slavic speakers; for Slavic speakers it gives roughly 6–9 months to B2, so the range is not universal for anyone starting from zero.
- **partially_supported** (section 5, found by model): "Then add a buffer for a late finish, since extra half-years trigger the minimum charge [S1]."  
  The draft drops the condition that the charge applies only after the standard length plus one free year.
- **uncited** (section 5, found by model): "They are the same either way, so they will not decide the comparison."  
  Uncited and contradicted by S1: the Czech route adds a preparatory year of living costs (4 years versus 3), and S1 says this extra year is a deciding factor.

### Problems found by the fact-checker (round 2)

- **uncited** (section 4, found by model): "These costs are the same whether you study in Czech or English, so they belong in both budgets."  
  Checkable claim with no source marker, although S1 states it.
- **uncited** (section 4, found by model): "Prague will likely sit at the upper end and smaller cities lower, but check actual rent in your target city."  
  Comparison of city costs has no source marker.
- **uncited** (section 5, found by model): "The yearly amounts are the same on both routes, but the Czech route adds a language year, and that means an extra year of living costs on top of the course fee."  
  Checkable claim with no source marker, although S1 states it.
- **uncited** (section 5, found by model): "If you already speak some Czech, or can learn it before you apply, the Czech-taught route is likely cheaper over a full degree. If speed matters more, the English-taught fee buys you a year."  
  Cost and time comparison has no source marker.

### Problems found by the fact-checker (round 3)

- **uncited** (section 5, found by model): "These are needed on either route, but the Czech route adds a language year, so you also pay for an extra year of living."  
  This checkable comparison has no source marker, although S1 supports it.
