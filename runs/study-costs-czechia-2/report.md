# Run `study-costs-czechia-2`

## Run: 2026-12-20T15:44:59+00:00

LangSmith trace: https://smith.langchain.com/public/6bfc1502-254e-4423-a870-eab88e846871/r

| Agent | Seconds | What happened |
|---|---:|---|
| researcher | 27.3 | 47 search hits, 12 pages read, 6 sources kept, 0 facts dropped because their quote was not on the page |
| outliner | 13.2 | 5 sections planned, 0 key claims removed for having no valid source |
| writer | 22.6 | first draft: 5 sections, 1134 words |
| fact_checker | 33.1 | round 1: 18 claims checked, 6 problem(s), sent back to the writer |
| writer | 23.4 | revision 1: rewrote section(s) 1, 2, 3, 4, 5 |
| fact_checker | 37.7 | round 2: 20 claims checked, 4 problem(s), sent back to the writer |
| writer | 17.3 | revision 2: rewrote section(s) 1, 3, 4 |
| fact_checker | 32.3 | round 3: 19 claims checked, 6 problem(s), revision limit reached, open issues go to the editor for removal |
| editor | 17.2 | 1168 to 1092 words in 1 attempt(s) |
| seo | 7.4 | slug 'czech-republic-study-costs-non-eu' |

| Model | Input tokens | Output tokens |
|---|---:|---:|
| `claude-haiku-5-5` | 83,390 | 6,938 |
| `claude-sonnet-5-5` | 49,280 | 12,627 |
| `claude-opus-5-5` | 52,641 | 13,820 |

### Problems found by the fact-checker (round 1)

- **uncited** (section 1, found by model): "Health insurance is compulsory."  
  This is a checkable factual claim with no source marker, and S3 lists exemptions such as EU students, bilateral-agreement countries and Erasmus+ students.
- **uncited** (section 2, found by model): "you need Czech good enough to follow lectures and pass exams, which usually means a year or more of language preparation first."  
  No source is cited, and S5 only says 'many' internationals spend a year in preparation, not that it usually takes a year or more.
- **uncited** (section 3, found by model): "Over a 12-month year, that range comes to roughly 6,000 to 9,600 euros before tuition and insurance."  
  This is a calculated figure with no source marker, although the arithmetic from S4's monthly range is correct.
- **partially_supported** (section 4, found by model): "The figure most often quoted is CZK 115,810 for one year [S4]. Treat it as the ministry's worked example, not a fee."  
  S4 gives the figure and calls it the ministry's worked example, but no source says it is the figure 'most often quoted'.
- **partially_supported** (section 4, found by model): "It is handled by public higher education institutions, not by the ministry [S1]."  
  S1 covers only recognition of foreign higher education; S2 says a foreign secondary certificate, which bachelor's applicants need recognised, is handled by the competent regional authority.
- **uncited** (section 5, found by code): "**Add 12 months of living costs.** Use the dormitory or shared-flat figure if that is realistic, and the higher figure if you want your own flat."  
  The sentence states a figure or date without a citation.

### Problems found by the fact-checker (round 2)

- **uncited** (section 1, found by model): "The visa process asks you to prove you have money before you arrive."  
  This checkable claim has no citation, although S4 and S5 both describe the proof-of-funds requirement.
- **partially_supported** (section 3, found by model): "Multiplying that monthly range by 12 gives roughly 6,000 to 9,600 euros a year before tuition and insurance [S4]."  
  S4 gives only the monthly range; the arithmetic is correct, but the annual figure is the writer's own calculation and S4 does not state it.
- **uncited** (section 4, found by model): "These are not three ways of saying the same thing, so don't assume any one of them is the amount that applies to you."  
  No source makes this comparison, and S2's formula over 12 months (46,950 + 11 × 6,260) comes to exactly 115,810 CZK, so the S2 and S4 figures actually agree; only S5's 124,500 differs.
- **partially_supported** (section 4, found by model): "It is carried out by public higher education institutions, not at the education ministry [S1]."  
  S1 says the ministry decides when no public institution covers the area of education and also acts as the appeal body, so 'not at the education ministry' drops those conditions.

### Problems found by the fact-checker (round 3)

- **uncited** (section 1, found by model): "Czech-taught and English-taught programmes sit in very different price brackets, and that choice shapes the whole budget more than any other."  
  This comparison of tuition levels is checkable but has no source marker.
- **uncited** (section 3, found by model): "Most students at the start of their studies will sit in the dormitory or shared-flat range"  
  This claim about what most students do has no source; S4 only says a dormitory or shared flat is usually the cheapest place to start.
- **uncited** (section 3, found by model): "For a student on an English programme, it comes on top of fees that may already be several thousand euros."  
  The English-programme fee level is checkable but has no source marker.
- **partially_supported** (section 4, found by model): "Over 12 months (the initial period plus 11 additional months), that comes to 115,810 CZK, the same total [S2, S4]."  
  The arithmetic is correct, but neither source says the initial period is one month or that the S2 formula yields S4's 115,810 figure, so the reconciliation is the writer's own inference.
- **uncited** (section 4, found by model): "It is normally carried out by a public higher education institution covering your area of education."  
  This sentence has no source marker, although S1 supports it.
- **uncited** (section 3, found by code): "Multiply that monthly range by 12 and you get roughly 6,000 to 9,600 euros a year, before tuition and insurance."  
  The sentence states a figure or date without a citation.

## Resume: 2026-12-20T15:54:49+00:00

LangSmith trace: https://smith.langchain.com/public/11e9587c-7f09-42f6-a834-4e257519b6d5/r

| Agent | Seconds | What happened |
|---|---:|---|
| human | 0.0 | asked for changes: 1) Health insurance: remove the statement that students must register with PVZP, the bilateral-agreement advice, and the CZK 17,000 price. They come from an outdated article; students can now choose any authorised insurer. Keep only that insurance is compulsory and comes back every year, and tell readers to compare current prices with several insurers. 2) Proof of funds: over 12 months the formula (the initial amount plus the monthly amount for each additional month) gives exactly CZK 115,810, so say that these two sources agree and that only the third guide gives a different figure. 3) Delete the sentence that says the multiplication is our own arithmetic. |
| editor | 13.9 | 1092 to 1026 words in 1 attempt(s) |
| seo | 5.4 | slug 'non-eu-student-cost-czech-republic' |

| Model | Input tokens | Output tokens |
|---|---:|---:|
| `claude-sonnet-5-5` | 2,704 | 2,499 |
| `claude-haiku-5-5` | 2,584 | 1,102 |

## Resume: 2026-12-20T20:28:26+00:00

LangSmith trace: https://smith.langchain.com/public/c9a31bc7-8d5a-4ea2-9d2a-495ffce705b4/r

| Agent | Seconds | What happened |
|---|---:|---|
| human | 0.0 | approved |
| publisher | 0.0 | written to output/non-eu-student-cost-czech-republic.md |

| Model | Input tokens | Output tokens |
|---|---:|---:|
