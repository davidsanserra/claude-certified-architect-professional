# Artifact · Cost and latency telemetry (Lumen Insurance, Oct 2026)

> Synthetic data. Tokens = mean **per request**, read from `response.usage`. Prices used (Claude API, `claude-opus-5-5`):
> input $4/MTok · output $20/MTok · 5-min cache write $5/MTok (1.25×) · cache read $0.20/MTok.
> ⚠️ Verify in the docs — always check current prices on the pricing page before deciding.
> **Cache hit rate** = `cache_read / (input + cache_write + cache_read)`.

## Route 1 · `claims-assistant` (interactive, user waiting; `claude-opus-5-5`, effort `medium`, ~25,000 requests/week)

Stable prefix ≈ 12,000 tokens (system prompt + 6 tools + claims-handling manual) with `cache_control` on the last block of the system prompt.

| Week | Release | input | cache_write | cache_read | output | Hit rate | Cost/request | Cost/week | TTFT p50 | Total latency p95 | Quality (nightly eval, 200 cases × 3) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| W40 | v2.2 | 1,600 | 1,300 | 10,700 | 900 | 78.7% | $0.0330 | $826 | 1.9 s | 11.8 s | 0.91 ± 0.02 |
| W41 | v2.2 | 1,620 | 1,250 | 10,780 | 910 | 79.0% | $0.0331 | $827 | 1.9 s | 11.9 s | 0.91 ± 0.02 |
| W42 | **v2.3** | 1,610 | 12,050 | 240 | 905 | 1.7% | $0.0848 | $2,121 | 3.4 s | 13.6 s | 0.91 ± 0.02 |
| W43 | v2.3 | 1,590 | 11,980 | 330 | 900 | 2.4% | $0.0843 | $2,108 | 3.4 s | 13.5 s | 0.92 ± 0.02 |

*v2.3 changelog:* "Added the line `Current date and time: {datetime.now().isoformat()}` at the start of the system prompt so the assistant can compute claim-reporting deadlines. Tools are now sorted alphabetically on every request from the config dict."

## Route 2 · `nightly-policy-summary` (scheduled job 02:00–04:00; nobody waits for the response; results are read at 09:00)

| Model / effort | Requests/night | input | cache_read | output | Cost/request | Cost/week | Invocation mode |
|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` / `high` | 40,000 | 6,000 | 2,000 | 1,500 | $0.0544 | $15,232 | Synchronous Messages API, 50 parallel threads, frequent 429s with retries |

## Route 3 · `intent-classifier` (assigns 1 of 9 intents; synchronous, latency budget p95 < 3 s)

| Configuration | Requests/week | input | cache_read | output (incl. thinking) | Cost/request | Cost/week | p95 | Accuracy (eval 400 cases × 3 reps, 95% CI) |
|---|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` / `xhigh` (current) | 300,000 | 800 | 3,000 | 1,200 | $0.0278 | $8,340 | 6.1 s | 0.962 ± 0.012 |
| `claude-opus-5-5` / `low` (trial) | 300,000 | 800 | 3,000 | 150 | $0.0068 | $2,040 | 1.6 s | 0.958 ± 0.012 |

## Questions this artifact lets you answer
1. What changed in W42, and why did cost and TTFT rise together while quality stayed flat? What is the fix that doesn't touch quality?
2. Which "free" lever applies to route 2, and roughly how much does it save?
3. On route 3, is the accuracy difference between `xhigh` and `low` significant? What decision would you make, and what would you monitor after the change?
