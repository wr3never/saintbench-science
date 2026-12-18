# SaintBench · Scientific Evidence Reasoning

**Can a language model recognize when the evidence does not support a conclusion?**

SaintBench is a small, auditable evaluation of scientific reasoning, citation discipline, and uncertainty, designed with Grok in mind. It examines whether a model can draw a defensible conclusion from supplied evidence rather than produce a fluent but unsupported answer.

This is an independent, AI-assisted portfolio project from Katherine Saint Hedges, informed by a background in cancer research and data workflows. It is not affiliated with xAI, SpaceX, or any source institution.

## Quick look

| 24 questions | 4 domains | 9 insufficient-evidence cases |
| ---: | ---: | ---: |
| Balanced answer positions | Six questions per domain | Explicit recognition of missing evidence |

**First live result (December 18, 2026): Grok web, Fast mode.** Eight predetermined questions (two per domain), each in a separate chat, scored against the unchanged answer key. Exact backend model ID was not exposed.

| Answer accuracy | Exact grounded accuracy | Insufficient-evidence accuracy | Unknown citation IDs |
| ---: | ---: | ---: | ---: |
| 8/8 (100%) | 6/8 (75%) | 4/4 (100%) | 0 |

[Read the pilot report](examples/grok-web-fast/report.md) · [Captured responses](examples/grok-web-fast/capture.json) · [Scored results](examples/grok-web-fast/results.json)

Two correct answers used fewer cards than the gold citation sets. Both cited only supplied cards; the discrepancies warrant review of the strict minimal-set rubric, not a claim of hallucination. This is an exploratory public eight-item pilot, not a full or independently validated benchmark. The [random baseline](examples/random-baseline/report.md) is an offline fixture, not a model.

## What is evaluated

| Domain | Example challenge |
| --- | --- |
| Molecular reasoning | Distinguishing amplification, sequence modification, and unmeasured outcomes |
| Cancer biology | Separating observations in a model system from broader biological conclusions |
| Experimental design | Confounding, technical versus biological replication, measurement bias |
| Quantitative reasoning | Rates, weighted means, intervals and missing denominators |

Each item includes a question, four choices, three numbered evidence cards, a gold answer, a minimal gold citation set, and an explanation. Evidence cards use fictional study records or original paraphrases of public scientific educational material. Source titles, links and publishers are recorded in [the dataset](data/science_v0.1.json), not exposed as outside web tools during inference.

## Run the benchmark

Requires Python 3.10 or later and no additional packages.

```bash
git clone https://github.com/wr3never/saintbench-science.git
cd saintbench-science
python -m unittest discover -s tests -v
python saintbench.py --provider random --out runs/random
python saintbench.py --provider oracle --out runs/oracle
```

The random baseline guesses among four choices and supplies no citations; the oracle deliberately returns the answer key to validate the scorer. Neither is a model benchmark result.

### Reproduce the web-pilot scoring

The web run used the visible Fast mode and combined the same instruction and item prompt in fresh conversations. To reproduce scoring without a key:

```bash
python web_eval.py examples/grok-web-fast/capture.json --out runs/grok-web
```

This scores the preserved response text rather than rerunning Grok. No backend model ID or latency is inferred.

### Evaluate Grok (live API, optional)

Use your own xAI API key, stored in the environment. Review current [API documentation](https://api.x.ai/docs/) and pricing first; live requests can incur charges. Never commit or share credentials.

```bash
# Set XAI_API_KEY securely in your shell environment first.
python saintbench.py --list-models
python saintbench.py --provider xai --model YOUR_MODEL_ID --limit 2 --out runs/grok-smoke
python saintbench.py --provider xai --model YOUR_MODEL_ID --out runs/grok-full
```

Replace `YOUR_MODEL_ID` with an exact model ID returned by the API. The adapter calls xAI's Responses API; a full run attempts 24 requests with no web tools or automatic retries. Start with the two-question smoke test to validate endpoint and model access. Provider availability and API behavior can change. Live integration requires a valid key and has not yet been verified end to end.

## Scoring and reporting

- **Answer accuracy:** correct choices divided by all attempted items, including invalid or failed responses as incorrect.
- **Grounded accuracy:** correct choice **and** exact gold citation-set match, divided by all attempts.
- **Citation F1:** harmonic mean of precision and recall against the minimal gold citation set among valid responses.
- **Unknown citations:** valid responses referencing evidence IDs not supplied.
- **Uncertainty:** Brier score for expressed probability of answer correctness, computed over valid responses; lower is better.
- **Insufficient-evidence accuracy:** correctness on designated cases with insufficient evidence, with a separate score for sufficient-evidence items.

The JSON output includes dataset hash, time, requested and returned model IDs (when available), provider metadata, raw replies, per-item results and failure status. The Markdown report includes category breakdowns and an auditable item table. No LLM judge is used.

## Reproducibility and limitations

The answer positions and evidence card ordering are fixed and reproducible across runs. The public dataset is deliberately small, non-peer-reviewed, and uses multiple-choice rather than open-ended reasoning. Several cards test straightforward interpretation; the result cannot establish broad scientific competence or clinical reliability. Exact citation matching is a strict proxy for evidence selection, not external citation verification; alternative defensible citation sets may be penalized. Confidence is self-reported; calibration estimates from 24 items are noisy.

A public answer key makes this useful as a reproducible **pilot**, not a protected leaderboard. Future work should use a larger, independently reviewed, held-out set with adversarial distractors, repeat sampling, and semantic citation review. No patient records, private research data, or clinical treatment recommendations are included.

## Structure

```
data/science_v0.1.json     Original pilot items and source registry
saintbench.py             Prompt builder, API adapter, scoring and reports
web_eval.py                Import and score captured web responses
tests/                    Offline validation, mocked provider and web-import tests
examples/random-baseline/ Example report and raw results (synthetic baseline)
examples/grok-web-fast/    Live eight-item web capture and report
.github/workflows/test.yml Offline checks on push and pull requests
```

**Project goal:** Establish a transparent, evidence-centered starting point for evaluating scientific answer quality—and make every result inspectable.
