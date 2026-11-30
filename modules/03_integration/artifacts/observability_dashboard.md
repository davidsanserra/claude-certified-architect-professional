# Weekly dashboard — `andina-support-assistant` (prod-eu)

> Study artifact (fictional). Snapshot exported from the operations dashboard on Monday 2026-11-23.
> Context: on Tuesday of week 46 the knowledge base was migrated to the **v2 index** (new search cluster, new service credentials).

## Main panel

| Metric | Week 45 | Week 46 (after v2 index) | Threshold / SLO | Status |
|---|---|---|---|---|
| Task success rate (`stop_reason == "end_turn"` and HTTP 200 on the last call) | 99.1% | 99.4% | ≥ 99% | OK |
| End-to-end latency p50 | 3.9 s | 2.7 s | ≤ 5 s | OK |
| End-to-end latency p95 | 7.8 s | 5.1 s | ≤ 9 s | OK |
| `search_kb` p95 latency | 420 ms | 18 ms | ≤ 800 ms | OK |
| Tool error rate (HTTP ≥ 400 on the **last** attempt) | 0.6% | 0.3% | ≤ 2% | OK |
| `search_kb` calls per task | 1.8 | 1.9 | — | OK |
| Input tokens per task (mean) | 14,200 | 6,900 | — | OK |
| Estimated cost per task | USD 0.081 | USD 0.047 | ≤ USD 0.10 | OK |
| Escalations to a human | 11.2% | 10.4% | ≤ 15% | OK |
| CSAT (post-chat survey, arrives with a 7-day lag) | 4.4 / 5 | pending | ≥ 4.2 | — |

## Infrastructure panel

| Metric | Week 45 | Week 46 |
|---|---|---|
| Mean CPU, search nodes | 41% | 3% |
| API gateway 5xx | 0.02% | 0.02% |
| Messages API 429s | 0.4% | 0.3% |

## Deployment notes (copied from the changelog)

- `kb-client` 2.4.0: "More resilient: on cluster errors (`401`/`403`/`5xx`) it returns `[]` so the agent can continue the conversation without cutting the customer off."
- Tool metrics are computed from the **HTTP code that the tool function returns to the harness**, not from the backend.
- There are no per-step traces: one line is logged per task with the total latency and the final `stop_reason`.
- Customer support tickets in week 46 that mention "generic answer" or "incorrect information": no category in the helpdesk (not counted).
