# SaintBench evaluation report

**Run:** random fixture (not a model)
**Dataset:** saintbench-science v0.1.0
**Timestamp (UTC):** 2026-12-18T17:56:44.005530+00:00
**Dataset SHA-256:** `b77ee5838029cd166499b67a821671f92a7570118bafe110302f19acf3188cc6`

**Offline fixture — this report is not evidence of Grok performance.**

| Metric | Result |
| --- | ---: |
| Attempts | 24 |
| Valid responses | 24 |
| Answer accuracy (all attempts) | 25.0% |
| Grounded accuracy (correct answer + exact citations) | 0.0% |
| Exact citation match (all attempts) | 0.0% |
| Citation F1 (valid responses) | 0.000 |
| Unknown citation rate (valid responses) | 0.0% |
| Brier score (valid responses, lower is better) | 0.188 |
| Insufficient-evidence accuracy (all attempts) | 44.4% |
| Sufficient-evidence accuracy (all attempts) | 13.3% |

## Category breakdown

| Category | Attempts | Valid | Answer accuracy | Grounded accuracy |
| --- | ---: | ---: | ---: | ---: |
| Cancer Biology | 6 | 6 | 16.7% | 0.0% |
| Experimental Design | 6 | 6 | 16.7% | 0.0% |
| Molecular Reasoning | 6 | 6 | 50.0% | 0.0% |
| Quantitative Reasoning | 6 | 6 | 16.7% | 0.0% |

## Item-level audit

| ID | Gold | Response | Expected citations | Returned citations | Grounded |
| --- | --- | --- | --- | --- | --- |
| M01 | C | A | E1, E2, E3 |  | no |
| M02 | D | A | E1, E2 |  | no |
| M03 | D | C | E1, E2 |  | no |
| M04 | B | B | E1, E2 |  | no |
| M05 | B | B | E2, E3 |  | no |
| M06 | B | B | E1, E2 |  | no |
| C01 | B | A | E1, E2 |  | no |
| C02 | C | A | E1, E2 |  | no |
| C03 | D | D | E1, E2 |  | no |
| C04 | D | A | E1, E2 |  | no |
| C05 | D | A | E1, E3 |  | no |
| C06 | C | A | E1, E3 |  | no |
| D01 | A | B | E1, E2 |  | no |
| D02 | C | B | E1, E2 |  | no |
| D03 | D | A | E2, E3 |  | no |
| D04 | A | B | E1, E2 |  | no |
| D05 | C | D | E1, E3 |  | no |
| D06 | B | B | E2, E3 |  | no |
| Q01 | B | D | E2, E3 |  | no |
| Q02 | A | C | E1, E2, E3 |  | no |
| Q03 | A | A | E1, E3 |  | no |
| Q04 | C | B | E2, E3 |  | no |
| Q05 | A | D | E1, E2, E3 |  | no |
| Q06 | A | C | E1, E3 |  | no |

Pilot only: small public, non-peer-reviewed dataset. Exact citation match is a strict proxy, not semantic source verification. No clinical use.
