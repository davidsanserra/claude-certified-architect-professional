# Artifact · Deprecation notice + regression results

> Study scenario dated **Sep 15, 2026**. The model IDs and behavior changes are real per Anthropic's
> migration guide (Nov 2026); the **metrics are synthetic**. Retirement dates: ⚠️ Verify in the docs — always check the
> official deprecations page before planning.

## 1. Notice (internal summary from the platform team)

```text
SUBJECT: Model deprecation on a production route — action required
Affected model ............: claude-sonnet-4-5-20250929
Status ....................: Deprecated (Claude API, Claude Platform on AWS, Google Cloud Anthropic-managed, Foundry)
Retirement ................: Nov 30, 2026 → from that date, requests fail (404)
Recommended replacement ...: claude-sonnet-5-5
Affected routes ...........: R1 email-classifier (≈ 1.2M requests/month)
Bedrock / Vertex note .....: those platforms set their own schedule; review separately.

INFORMATIONAL (no deprecation):
Route R2 claims-analyst uses claude-opus-5. claude-opus-5-5 is available (20% cheaper per token,
cache reads $0.20/MTok). Optional migration.
```

## 2. Current route configuration

| Route | Model | Relevant request | Business objective |
|---|---|---|---|
| R1 email-classifier | `claude-sonnet-4-5-20250929` | No `thinking`; JSON forced via **prefill** of the assistant turn `{"category": "`; `max_tokens=300` | Route emails to 6 queues; wrong queue = +1 day to resolution |
| R2 claims-analyst | `claude-opus-5` | `thinking={"type": "disabled"}`; no `effort` (on Opus 5 = `high`); the system prompt says "write your step-by-step reasoning inside `<reasoning>` before the conclusion" | Coverage report for the claims handler; error = improper payout or unfair denial |

**R2 golden set:** 120 cases. 70% of the reference answers were generated with `claude-opus-5`, and a human reviewed 10% of them. The "ref-match" metric measures similarity to that reference; "rubric" is a judge with verifiable criteria (cites the correct clause, correct amount, doesn't invent exclusions); "human" is a blind sample of 40 cases.

## 3. Regression results (offline eval, 3 trials per case)

### R1 · email-classifier (300 cases × 3)

| Config | HTTP 4xx | Accuracy (95% CI) | Valid JSON | input tok/req | output tok/req | p95 | Cost / 1,000 req |
|---|---|---|---|---|---|---|---|
| a) `claude-sonnet-4-5-20250929` (baseline) | 0% | 0.934 ± 0.016 | 99.1% | 1,450 | 60 | 1.8 s | $5.25 |
| b) `claude-sonnet-5-5`, unchanged code | **100%** (prefill not supported) | — | — | — | — | — | — |
| c) `claude-sonnet-5-5` + `output_config.format`, no `effort` (default `high`) | 0% | 0.951 ± 0.014 | 100% | 1,890 | 420 | 4.9 s | $7.98 |
| d) `claude-sonnet-5-5` + `output_config.format`, `effort: "low"` | 0% | 0.946 ± 0.015 | 100% | 1,890 | 110 | 2.1 s | $4.88 |

Notes: input rises ≈ 30% for the same text (new tokenizer since generation 5; lower per-token price: $2/$10 vs $3/$15).

### R2 · claims-analyst (120 cases × 3)

| Config | HTTP 4xx / refusals | Ref-match | Rubric | Human (n=40) | Latency p50 | Cost/task |
|---|---|---|---|---|---|---|
| e) `claude-opus-5` (baseline, thinking disabled, default effort `high`) | 0% / 0% | 0.88 | 0.87 | 0.88 | 9.5 s | $0.071 |
| f) `claude-opus-5-5`, unchanged code | **100% HTTP 400** (`thinking.type.disabled` not supported) | — | — | — | — | — |
| g) `claude-opus-5-5`, `thinking` removed, `<reasoning>` kept, no `effort` (default **`medium`**) | 0% / **4%** `refusal` (`stop_details.category: reasoning_extraction`) | 0.84 | 0.90 | 0.91 | 8.1 s | $0.052 |
| h) `claude-opus-5-5`, no `thinking`, no `<reasoning>`, explicit `effort: "medium"` | 0% / 0% | 0.85 | 0.91 | 0.92 | 7.4 s | $0.046 |
| i) `claude-opus-5-5`, same as h) with `effort: "low"` | 0% / 0% | 0.83 | 0.88 | 0.89 | 4.9 s | $0.029 |
| j) `claude-opus-5-5`, same as h) with `effort: "high"` | 0% / 0% | 0.86 | 0.92 | 0.92 | 12.3 s | $0.064 |

## Questions this artifact lets you answer
1. Which route has a binding deadline constraint and which can be deferred? What do you do with each?
2. Why does "ref-match" say every Opus 5.5 configuration is worse while the rubric and the human say the opposite?
3. Which code changes are blocking (fail with a 400) and which are tuning changes (alter behavior without an error)?
4. Given the R1 data, which `effort` do you choose, and why isn't "just changing the model string" enough?
