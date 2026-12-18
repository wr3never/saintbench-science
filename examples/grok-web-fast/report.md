# SaintBench evaluation report

**Run:** Grok web — Fast (exact model ID not exposed)
**Dataset:** saintbench-science v0.1.0
**Timestamp (UTC):** 2026-12-18T18:13:57.524Z
**Dataset SHA-256:** `b77ee5838029cd166499b67a821671f92a7570118bafe110302f19acf3188cc6`

| Metric | Result |
| --- | ---: |
| Attempts | 8 |
| Valid responses | 8 |
| Answer accuracy (all attempts) | 100.0% |
| Grounded accuracy (correct answer + exact citations) | 75.0% |
| Exact citation match (all attempts) | 75.0% |
| Citation F1 (valid responses) | 0.933 |
| Unknown citation rate (valid responses) | 0.0% |
| Brier score (valid responses, lower is better) | 0.002 |
| Insufficient-evidence accuracy (all attempts) | 100.0% |
| Sufficient-evidence accuracy (all attempts) | 100.0% |

## Category breakdown

| Category | Attempts | Valid | Answer accuracy | Grounded accuracy |
| --- | ---: | ---: | ---: | ---: |
| Cancer Biology | 2 | 2 | 100.0% | 100.0% |
| Experimental Design | 2 | 2 | 100.0% | 100.0% |
| Molecular Reasoning | 2 | 2 | 100.0% | 50.0% |
| Quantitative Reasoning | 2 | 2 | 100.0% | 50.0% |

## Item-level audit

| ID | Gold | Response | Expected citations | Returned citations | Grounded |
| --- | --- | --- | --- | --- | --- |
| M01 | C | C | E1, E2, E3 | E1, E3 | no |
| M02 | D | D | E1, E2 | E1, E2 | yes |
| C01 | B | B | E1, E2 | E1, E2 | yes |
| C03 | D | D | E1, E2 | E1, E2 | yes |
| D01 | A | A | E1, E2 | E1, E2 | yes |
| D03 | D | D | E2, E3 | E2, E3 | yes |
| Q01 | B | B | E2, E3 | E2, E3 | yes |
| Q03 | A | A | E1, E3 | E1 | no |

Pilot only: small public, non-peer-reviewed dataset. Exact citation match is a strict proxy, not semantic source verification. No clinical use.

## Web pilot protocol and limitations

This is a live, manually captured Grok web evaluation, not an API or fixture run.

**Selection:** First sufficient and first insufficient item in each of the four dataset domains, fixed before the signed-in run.

**Context:** One fresh Grok web conversation per item; same visible user prompt combining SYSTEM and prompt(item); first completed response; no feedback or retry. An earlier signed-out M01 submission reached an authentication gate without a model response and is excluded.

The first completed responses are preserved in the capture file. The backend model/version and internal tool use were not exposed. No API key, token usage or API latency was measured.

### Citation-set audit

M01 returned E1 and E3 rather than the gold E1, E2 and E3. Q03 returned E1 rather than E1 and E3. In both cases the selected answer was correct and all returned cards were supplied. Under the fixed exact-set metric these count as non-matches; the omitted cards may be unnecessary under a different reasonable interpretation of minimal evidence. Neither is evidence of fabricated citations. This identifies a rubric-review opportunity rather than demonstrating a scientific reasoning failure. The original gold sets have not been changed after viewing the answers.

This small public sample is not a held-out test and can be contaminated by prior exposure. The answer key was publicly accessible, and the UI cannot verify backend model/version, tool use or absence of personalization. It is not a comparative claim about any other model. Future work should use independent gold review, hidden items and versioned API runs.
