# Module 03 — Integration (21%, the heaviest domain)

> About 13 of the 60 scored items. Almost every item in this domain gives you **an artifact** (tool config, trace, throughput log, dashboard, design doc) and asks for the control that relieves the binding constraint. Practice with the files in [`artifacts/`](artifacts/) and with [`lab.py`](lab.py).

## 1. Blueprint objectives covered

| ID | Objective (in English, as on the exam) | Section |
|---|---|---|
| D3.1 | Least-Privilege Tool Configuration | [3.1](#31-d31--least-privilege-tool-configuration) |
| D3.2 | Authentication and Authorization Posture | [3.2](#32-d32--authentication-and-authorization-posture) |
| D3.3 | Relieving the Binding Performance Constraint | [3.3](#33-d33--relieving-the-binding-performance-constraint) |
| D3.4 | Instrumentation and Monitoring Gaps | [3.4](#34-d34--instrumentation-and-monitoring-gaps) |
| D3.5 | Retrieval Architecture Selection (+ chunking/indexing from the pre-Dec-7 guide) | [3.5](#35-d35--retrieval-architecture-selection) |
| D3.6 | Connection Mechanism Selection | [3.6](#36-d36--connection-mechanism-selection) |
| D3.7 | Progressive Discovery vs. Monolithic Context Loading | [3.7](#37-d37--progressive-discovery-vs-monolithic-context-loading) |
| D3.8 | Production Reliability Controls | [3.8](#38-d38--production-reliability-controls) |

## 2. Mental map

- **What the agent can do** (D3.1) and **which identity it acts as** (D3.2) make up the risk surface: first cut capability, then bind every call to the user's identity and get secrets out of the context.
- **How it connects** (D3.6) and **how much context it loads up front** (D3.7) determine latency, cost, and tool-selection accuracy: MCP for reuse with standard auth, a direct API for a hot path, tool search / Skills for large catalogs.
- **Where it gets its knowledge** (D3.5): full corpus in context if it fits and is stable; indexed RAG (with *contextual retrieval*) if it is large; agentic search if the data is live, structured, or needs exact matches.
- **How it performs** (D3.3): identify the binding constraint (accuracy or latency) and pull the lever that does the least damage to the other.
- **How it survives in production** (D3.8) and **how you find out when it doesn't** (D3.4): retries with backoff + jitter that honor `retry-after`, idempotency for side effects, circuit breakers and fallback; and per-step traces that surface retries, silent fallbacks, and ungrounded answers.
- Cross-cutting exam rule: **deterministic controls in the harness > instructions in the prompt**.

## 3. Key concepts

### 3.1 D3.1 — Least-Privilege Tool Configuration

**Core idea.** Every tool is capability + context. When a tool is unnecessary or too broad, the order of preference is fixed, and the exam rewards it in that order:

| Priority | Action | When | Example |
|---|---|---|---|
| 1 | **Remove** | No declared task needs it, or it is redundant with a narrower one | `send_email` on an agent that only replies in chat; `export_customers_csv` in support |
| 2 | **Scope down** | The task needs it, but with less reach: resource, action, rows, amount, recipients, network | `get_order` with `orders:read:*` → only the authenticated customer's orders; `create_refund` with no cap → USD 200 cap; `run_sql` as owner → read-only role on a view |
| 3 | **Replace with a context-efficient pattern** | The capability is needed but its shape is wrong: returns too much, is generic or opaque | Free-form `run_sql` → `get_sales_metrics(region, period)`; `bash` → dedicated `extract_pdf_text` tool; 40k-token result → field projection / pagination / *programmatic tool calling* that filters before anything reaches the context |
| 4 | **Monitor** (audit) | Only for what remains after 1–3: a needed capability that is already minimal | Per-call audit log, alerts on anomalous usage |

**Decision table**

| Situation in the artifact | Correct option | Why |
|---|---|---|
| Tool with 0 calls in 30 days and outside the declared tasks | Remove it | Capability with no value = pure risk plus definition tokens |
| Needed tool with a wildcard *scope* (`*`, `admin`, `any_recipient`) | Narrow the *scope* / row filter / cap | Keeps the task, shrinks the blast radius |
| Huge tool result (tens of thousands of tokens) | Replace with a narrow tool or filter in code (PTC) | Least privilege is also *least context*: less data exposure and lower cost |
| `bash` / generic shell for one specific action | Promote it to a dedicated tool | The harness can validate arguments, gate, and audit; with bash it only sees an opaque string |
| MCP server with 46 tools of which 2 are used | `mcp_toolset` in allowlist mode: `default_config: {"enabled": false}` + `configs` with the 2 needed | Removes capability without losing the integration |
| Necessary irreversible action | Scope down + human gate (`always_ask` in Managed Agents) only there | Reversibility decides the gate (see D5.4) |

**Common distractors**
- "Add to the system prompt that it must not use X" → not a control; the model can be induced (prompt injection) to use it.
- "Monitor/alert on usage of X" when X can be removed → monitoring is the **last** resort, not the first.
- "Put everything on `always_ask`" in an unattended flow → blocks the flow and causes approval fatigue; it also doesn't reduce capability.
- "Raise `max_tokens` / enable compaction" for huge results → treats the symptom (context) and leaves the data overexposure in place.
- Watch out: `permission_policy: auto` in Managed Agents **is not a human checkpoint**: whatever the server deems safe runs without review.

### 3.2 D3.2 — Authentication and Authorization Posture

**Core idea.** The model must never *see* a secret or *choose* which identity it acts as. Identity comes from the end user (on-behalf-of), and secrets are injected outside the model's context.

| Anti-pattern | Risk | Mitigation |
|---|---|---|
| **Long-lived shared key in the prompt or in tool results** (`X-Api-Key: ...` in the system prompt, headers echoed in `debug`) | Exfiltration via prompt injection or logs; impossible to attribute or revoke per user | Get it out of the context: the harness/proxy injects it on the outbound call; short-lived, rotatable credentials; redact headers in results |
| **Agent running as a superuser service account** instead of acting **on behalf of** the user | Privilege escalation: any user gets whatever the service account can do; audit trail with no real subject | Delegated user token (OAuth / token exchange) with minimal *scopes*; the backend makes the authorization decision with RLS on the real identity |
| **Token passthrough in MCP** (the MCP server forwards to the downstream API the token it received from the client) | Explicitly **forbidden** by the MCP spec: bypasses audience-dependent controls, breaks auditing, and lets the server be used as a proxy with stolen tokens | The MCP server **MUST NOT** accept tokens not issued for it (validate `aud`); for the downstream call it obtains its own token (e.g., on-behalf-of token exchange) |
| **Secrets as environment variables in the agent's sandbox** | Any code the agent runs (or an injection) can read and exfiltrate the secret | **Vault + egress substitution**: in Managed Agents, `environment_variable` credentials appear in the sandbox as an opaque placeholder and the real value is substituted on egress only toward `allowed_hosts`; or a *custom tool* executed by your orchestrator, which already holds the credential |
| **Confused deputy** (a privileged component acts on behalf of a third party without verifying its authorization) | A user or injected content gets the agent/proxy to use *its* privileges: e.g., a `use_admin_account` parameter the model decides; an MCP proxy with a static client ID and cookie-based consent | Code makes the identity decision, not the model; per-client consent in the MCP proxy, exact validation of `redirect_uri` and `state`; minimal *scopes* with progressive elevation |
| Omnibus *scopes* (`*`, `admin:*`) requested up front | A stolen token opens everything; revoking breaks every flow | *Scope minimization*: minimal initial scopes and incremental elevation (`WWW-Authenticate scope=...`) |
| MCP session used as authentication | Session hijacking | The spec: servers **MUST** verify every request and **MUST NOT** use sessions as auth; random IDs bound to the user |

**Platform pieces that show up in options**
- MCP connector (Messages API, beta): `mcp_servers=[{"type": "url", "url": ..., "name": ..., "authorization_token": ...}]` + `tools=[{"type": "mcp_toolset", "mcp_server_name": ...}]`. The token is per request: issue it per user, not one shared across tenants.
- Managed Agents: **vaults** store credentials (MCP OAuth per server URL; `environment_variable` with egress substitution to `allowed_hosts`). `mcp_toolset`s default to `always_ask`. Hosted MCP accounts usually require an **OAuth bearer**, not the service's REST API key.

**Common distractors**
- "Encrypt the token in transit (TLS)" → already assumed; fixes neither audience nor privileges.
- "Rotate the master key every month" while keeping the pattern → shrinks the window, not the exposure.
- "SSO guarantees security" → it authenticates the user; it does not limit what the agent does with a service account.
- "Instruction: don't reveal other people's data" → authorization is enforced in the backend, never in the prompt.

### 3.3 D3.3 — Relieving the Binding Performance Constraint

**Core idea.** First name the binding constraint (which SLO is being missed: accuracy or latency?) and the floor for the other one. Then pick the lever that relieves the binding constraint with the least damage to the other. Read the numbers: the right lever attacks **the component that dominates** the time or the error.

| Lever | Effect on accuracy | Effect on latency | Cost | Use it when |
|---|---|---|---|---|
| **Retrieval depth (top-k)** ↑ | ↑ recall (until noise creeps in) | ↑ (more input tokens) | ↑ | Failures of the "the fact wasn't in the context" kind (low recall) |
| top-k ↓ | may ↓ | ↓ slightly | ↓ | Noise in the context, recall to spare |
| **Reranking** (retrieve ~150, keep ~20) | ↑ context precision | ↑ (+ one step) | ↑ | Recall is good but the useful chunks don't reach the top |
| **Model tier** ↓ (Opus → Sonnet → Haiku) | ↓ on hard tasks | ↓ | ↓ | There is headroom above the quality floor measured with evals |
| **Effort** ↓ (`output_config.effort`) | ↓ on complex reasoning | ↓ | ↓ | Simple task with surplus *thinking* (Opus 5.5 always thinks; modulate it with effort) |
| **Prompt caching** (stable prefix) | = | ↓ TTFT with long prefixes | ↓ (reads ~0.1x) | Large repeated prefix (system, tools, corpus) |
| **Parallelize** independent calls (parallel tool calls or deterministic *prefetch*) | = | ↓ large if sequential calls dominate | = | Independent lookups chained for no reason |
| **Programmatic tool calling** | = or ↑ (less noise) | ↓ (fewer round trips) | ↓ | Many chained calls or large intermediate results |
| **Batch API** | = | ↑↑ (asynchronous, up to 24 h) | ↓ ~50% | Offline work with no interactive SLA — never to reduce latency |
| **Streaming** | = | ↓ *perceived* latency (TTFT) | = | Interactive UX; does not reduce total time |

**Common distractors**
- Batch API to "improve latency" (it worsens latency; it improves cost).
- Dropping a tier without eval data showing the quality floor holds.
- Raising top-k when the problem is latency; lowering top-k when the problem is recall.
- Switching models when the failure originates in retrieval (official pattern: "a change in the data → look at retrieval first").

### 3.4 D3.4 — Instrumentation and Monitoring Gaps

**Core idea.** Failures in an agentic system are rarely "HTTP 500": they are hidden retries, silent fallbacks, tools that "successfully" return nothing, and fluent ungrounded answers. If you only measure the last call, the dashboard stays green while quality drops.

| Instrumentation gap | Failure it hides | What would have detected it |
|---|---|---|
| No **per-step traces** (one line per task) | You don't know which tool/subagent failed or on which turn | A span per model call and per tool, with a shared `trace_id` (OpenTelemetry) |
| Tool error rate measured on the **last attempt** only | Retries that hide instability; duplicates caused by retries | Count attempts, retries, and cause per tool |
| No **empty-result / fallback** metric | Retrieval returns `[]` and the agent answers from parametric knowledge | `retrieval.hits == 0` as an event; fallback rate; answers without citations |
| No **tokens/cost per task** (only per call) | Agent loops that multiply cost | Aggregate `usage` per trace: input, output, `cache_read_input_tokens`, number of turns |
| No **eval on a production sample** | Quality regressions while technical metrics stay green | Daily sampling + rubric/LLM-as-judge for groundedness and correctness, calibrated against humans |
| No breakdown by `stop_reason` | `max_tokens`, `refusal`, `pause_turn` counted as success | Counters per `stop_reason` |
| Lagging business metrics (7-day CSAT) as the only signal | Late detection | Immediate proxy signals: reopens, "generic answer," escalations |
| No `request_id` / `_request_id` in logs | Impossible to correlate with the provider | Log `response._request_id` and the `x-ratelimit-*` headers |

**OpenTelemetry.** The Python SDK 1.x can emit OpenTelemetry spans (the client's `open_telemetry` option; calls made inside your own span are nested in your trace). Useful for stitching agent steps, tools, and Claude calls into a single trace. *Exact attributes and content modes: ⚠️ Verify in the docs.*

**Red flag in artifacts.** Improvements that are "too good" after a change (search latency from 420 → 18 ms, input tokens halved, cluster CPU at 3%) usually mean **a step stopped doing work**, not that it got optimized.

### 3.5 D3.5 — Retrieval Architecture Selection

**Core idea.** Choose by corpus size and volatility, data shape, query pattern, latency, and cost. Not everything is a "vector DB."

| Architecture | Fits when | Fails when | Cost/latency |
|---|---|---|---|
| **Full corpus in context** (+ prompt caching) | It fits comfortably (Anthropic's rule: < ~200k tokens ≈ 500 pages → no RAG needed); with a 1M-token window, stable mid-size corpora; questions that span many documents | A corpus that grows or doesn't fit; every change rewrites the cache; many queries with different prefixes | No infrastructure; caching makes the repeated prefix cheap; latency ↑ with very long contexts |
| **Prebuilt RAG (index)** | Large corpus (millions of tokens), relatively stable, natural-language queries, low latency and high volume | Highly volatile data (stale index), exact matches if there are only embeddings, aggregate/structured questions | Upfront indexing cost; cheap, fast queries |
| **Agentic search with tools** (grep/glob/read, APIs, SQL through a narrow tool) | Live data (repos, tickets), structured data, exact identifiers, multi-step exploration | Strict latency SLA, high volume | More turns → more latency and tokens; zero indexing; always fresh |

**Matching data shape**

| Data / query shape | Appropriate retrieval |
|---|---|
| Prose (policies, manuals) + semantic questions | Hybrid embeddings + BM25, structure-based chunking |
| Exact identifiers (error codes, SKUs, function names) | Lexical (BM25) or grep; embeddings alone fail |
| Tables / metrics / aggregates | SQL or an API through a narrow tool, not row embeddings |
| Code | Agentic symbol/grep search over the live checkout |
| Logs / events | Time/field filters in the logging system |

**Chunking/indexing (pre-Dec-7 guide)**

| Strategy | When |
|---|---|
| Fixed size with overlap (e.g., ~800 tokens) | Reasonable baseline for homogeneous prose |
| Structure-based (headings, sections, clauses) | Hierarchical documents: don't split a clause in half |
| Semantic (cuts at topic changes) | Long unstructured prose |
| Parent-child / small-to-big | Retrieve a small chunk (precision) and pass the parent (context) |
| One record = one chunk (+ filterable metadata) | FAQs, tickets, product sheets |
| Metadata (country, version, date) as filters | Multi-country / multi-version corpus: filter before ranking |

**Contextual retrieval (Anthropic, engineering).** Problem: a chunk such as "The period is 30 days" loses which document/country it refers to. Solution: before indexing, a model generates a short context for each chunk (≈ 50–100 tokens) that situates it within the document, and that context is prepended to the chunk for both the **embedding** (*contextual embeddings*) and the **BM25** index (*contextual BM25*). Published results (top-20 retrieval failure rate):

| Configuration | Top-20 failure rate | Reduction |
|---|---|---|
| Baseline (embeddings) | 5.7% | — |
| Contextual embeddings | 3.7% | −35% |
| Contextual embeddings + contextual BM25 | 2.9% | −49% |
| + reranking (from ~150 candidates down to 20) | 1.9% | −67% |

Preprocessing cost with prompt caching of the document: ~USD 1.02 per million document tokens (one time). Recommended: pass ~20 chunks; merge embedding and BM25 results with *rank fusion* and deduplicate.

**Retrieval fallback configuration** (what the exam calls "fallback config")
- Score threshold: if no result clears the threshold → don't make things up: say "I don't know"/escalate, or widen the search (BM25 if the vector search failed, drop filters, agentic search).
- Index error ≠ empty result: a `401/403/5xx` from the cluster must **fail loudly** (and be measured), not be turned into `[]`.
- Record which path answered (index, lexical fallback, no context) for D3.4.

**Common distractors**
- Vector RAG for a corpus that fits in context and rarely changes (complexity with no benefit).
- Full corpus in context for tens of millions of tokens (it doesn't fit).
- Enlarging chunks to "give more context" instead of adding per-chunk context.
- A nightly index for data that changes every hour.

### 3.6 D3.6 — Connection Mechanism Selection

| Mechanism | Latency | Security | State | Choose it when |
|---|---|---|---|---|
| **MCP** (your own or a third-party server; MCP connector in the API or in Claude Code/Desktop/Managed Agents) | One extra hop (client ↔ MCP server); tool discovery | Standard auth (OAuth 2.1 over HTTP); beware of token passthrough and third-party servers (supply chain, prompt injection in results) | Protocol sessions; the server can be stateful | **Reuse**: the same integration is consumed by several clients/agents/teams; a tool catalog that evolves; you want to decouple the integration owner |
| **Direct API / custom tool / CLI** | Minimal: in-process call from the harness | Credentials in your backend; validation and gating in your code | You manage it | A single consumer, a hot path with a strict latency budget, a stable internal API; CLI when a robust tool already exists and the agent has a scoped shell |
| **Agent-to-agent handoff** (a subagent or another agent with its own context/tools) | High (another full loop) | Explicit trust boundary: the other agent has its own credentials and policies | Each agent keeps its own context; a summary is passed | Another domain with **its own reasoning, policies, and owner** (e.g., a compliance agent); context isolation; long parallelizable tasks |

**Common distractors**: "build an MCP server" for a single low-latency internal call with one consumer; "hand off to another agent" when a deterministic call is enough; "bash + curl" for actions that need gating/auditing (a dedicated tool is better).

### 3.7 D3.7 — Progressive Discovery vs. Monolithic Context Loading

**Core idea.** Loading everything up front costs tokens on every request and **degrades tool selection** (the docs indicate accuracy drops beyond ~30–50 tools). Progressive discovery keeps the fixed context small.

| Situation | Choice | Why |
|---|---|---|
| < 10 tools, all used on almost every request, small definitions | **Monolithic** | Tool search adds a step with no benefit |
| ≥ 10 tools, > 10k tokens of definitions, several MCP servers (hundreds of tools) | **Tool search** (`tool_search_tool_regex_20251119` or `tool_search_tool_bm25_20251119`) + `defer_loading: true` on most of them | Loads only the 3–5 relevant ones; the docs cite ~55k tokens of definitions reduced by > 85% |
| Very frequently used tools | Leave them **not** deferred (3–5) | Avoids a search on the common path |
| Task instructions/procedures that only sometimes apply | **Skills** (progressive disclosure: only the description is in context; `SKILL.md` and files are read when needed) | Small fixed context, knowledge available on demand |
| The app decides to change the tool set (mode, revocation) | *Mid-conversation tool changes* (`tool_addition`/`tool_removal`, beta) | Explicit control without breaking the cache |

**Details that show up in options**
- With tool search you **still send all definitions** in `tools`; `defer_loading` controls what enters the context. At least one tool (usually the search tool itself) cannot be deferred (400 if they all are).
- Discovered definitions are **appended** (not replaced) → the prefix cache is preserved. A tool with `defer_loading: true` cannot carry `cache_control`.
- In the MCP connector, `defer_loading` goes in the `mcp_toolset`'s `default_config`/`configs`.
- Trimming descriptions to one line to save tokens worsens selection: the right move is to defer, not to mutilate.

### 3.8 D3.8 — Production Reliability Controls

**Core idea.** A retry is safe only if the operation is idempotent. Messages API calls have no external side effects (retrying them costs money, it doesn't duplicate actions); **your tools do**. Client timeouts don't cancel server work: *timeout + retry = duplicated side effect* unless there is an idempotency key.

| Control | What it solves | Detail to remember |
|---|---|---|
| **Honor 429 + `retry-after`** | Rate limits (RPM, ITPM, OTPM) | Wait at least `retry-after`. A 429 caused by a **spend cap** has no `retry-after`, and retrying doesn't help |
| **Exponential backoff with jitter** | Synchronized retries (thundering herd) | `sleep = random(0, min(cap, base·2^n))` (full jitter); cap on attempts and on total time |
| **SDK default retries** | Transient errors | The SDK retries connection errors, 408, 409, 429, and ≥ 500 with backoff (default `max_retries=2`); default timeout 10 min. If you add your own wrapper, **a single owner of retries** (e.g., `max_retries=0` in the SDK) or you multiply attempts (3 × 4 = 12) |
| **Classify errors** | Don't retry what can't be recovered | `RateLimitError` (429) → wait and retry; `APIStatusError` ≥ 500 / 529 `overloaded_error` → retry; other 4xx → don't retry, fix the request; `APIConnectionError` (includes `APITimeoutError`) → retry *if the operation is idempotent* |
| **Idempotency keys** for side-effecting tools | Duplicates from transport retries **and** from the model re-issuing the call | The **harness** generates the key from the business intent (e.g., `ticket + order + amount`), not from `tool_use.id` (which changes if the model re-issues the call). The backend stores key → result and returns the same result on the retry |
| **Timeouts aligned with real latency** | Timeouts that fire before the backend's p99 | A timeout alone doesn't prevent duplicates; it reduces false timeouts. Combine it with idempotency |
| **Circuit breaker** | Retries against a dependency that is down (amplification) | Closed → open after N failures → half-open with probes; while open, fail fast or use the fallback |
| **Fallback routing** (another model, region, or platform) | Sustained 529/5xx, regional outage | Must respect the binding constraints: **residency** (don't jump to a prohibited region), **quality floor** (don't drop to a weaker tier without evals), model availability on the platform. Switching models invalidates the prompt cache |
| **Client-side rate limiting / queues** | Bursts at second :00 | Token bucket per ITPM, staggered workers, Batch API for offline work |

**Why timeouts + retries duplicate side effects (typical sequence)**
1. The harness calls `create_refund` with an 8 s timeout; the backend takes 11 s but **does** create the refund.
2. The client sees a timeout and retries → second refund.
3. If every retry times out, the harness returns `is_error: true` to the model, which **calls the tool again** with a new `tool_use.id` → third refund.
4. Fix: an idempotency key derived from the business intent, sent on every attempt (the `Idempotency-Key` header if the backend supports it, or your own key → result store), and a tool result that distinguishes "I don't know whether it was applied" from "it failed."

**Common distractors**
- "Disable retries" (you lose resilience) or "raise the timeout" as a complete fix (reduces, doesn't eliminate).
- "Instruct the model not to repeat the call."
- "More workers" in response to 429s (makes it worse).
- "Fall back to another region" when there is data residency.

## 4. Case study — Andina Retail, support assistant

**Context.** Andina Retail runs a support assistant (manual loop over the Messages API, Opus 5.5) to look up orders, explain policies, issue refunds ≤ USD 200, and escalate. Nightly reconciliation finds USD 1,412.30 in duplicates in a single day, the queue builds up delays every minute, and after migrating the knowledge base, complaints about "generic answers" rise despite a green dashboard.

**Artifacts:** [`overprivileged_agent_config.json`](artifacts/overprivileged_agent_config.json), [`throughput_error_trace.log`](artifacts/throughput_error_trace.log), [`observability_dashboard.md`](artifacts/observability_dashboard.md).

Key excerpt from the trace:

```text
10:03:12.401 trace=tr_8812 POST payments-api/v2/refunds idem_key=- timeout=8s app_attempt=1
10:03:20.402 trace=tr_8812 TIMEOUT after 8000ms
10:03:21.405 trace=tr_8812 POST ... idem_key=- app_attempt=2  -> 201 rf_77Q1
# reconciliation: rf_77P9 (created 10:03:19.877) and rf_77Q1 for the same order A-55120
```

**Reasoned resolution**

1. **Least privilege (D3.1)** on the config, in order:
   - *Remove*: `run_sql` (no declared task, `orders_owner` role on the primary), `export_customers_csv` (bulk PII, 3 uses), `send_email` (0 uses), `bash` (redundant and with secrets in env), the `crm` MCP server (46 tools, 9 uses, no task).
   - *Scope down*: `get_order` → only the authenticated customer's orders; `create_refund` → USD 200 cap and own orders only.
   - *Replace*: `get_order` returns 6,400 tokens including internal notes and payment data → a projection of the fields needed for order status.
   - *Monitor*: audit of `create_refund` and `create_ticket` (already minimal).
2. **AuthN/AuthZ (D3.2)**: non-expiring `svc-support-admin` account with `payments_admin` → an on-behalf-of token for the chat customer (or, if the backend doesn't support it, an intermediate service that enforces `customer_id` from the session, never from the model). Fallback key in the system prompt and secrets in the sandbox env → out; vault/egress or injection in the harness. MCP token shared across tenants → per tenant/user (and `crm` gets removed anyway).
3. **Reliability (D3.8)**:
   - Block [A]: 40 workers synchronized at :00, a fixed 1 s retry that ignores `retry-after=14`, and a double layer (SDK 3 × app 4 = 12 attempts). → a single owner of retries, honor `retry-after`, backoff with full jitter, stagger startup/token bucket per ITPM.
   - Block [B]: 8 s timeout < 11.4 s p99 and no idempotency key → duplicates from transport (tr_8812) and from the model re-issuing the call (tr_8830, `toolu_01BcY` → `toolu_01CdZ`). → `Idempotency-Key = hash(ticket, order, amount)` generated by the harness and reused across all attempts and re-issues; timeout above the p99; circuit breaker toward `payments-api`; when in doubt, the tool_result says "status unknown, do not retry; check `get_refund_status`."
4. **Monitoring (D3.4)** on the dashboard: `search_kb` latency 420 → 18 ms, cluster CPU 41% → 3%, input tokens halved, and the changelog entry "on 401/403/5xx return `[]`" → the v2 index is rejecting the credentials and the agent is answering **without context**; the tool error rate misses it because the function returns 200 with an empty list. Missing: an empty-retrieval/fallback metric, per-step traces, and a groundedness eval on a production sample.
5. **Retrieval (D3.5)**: the KB is ~4,000 articles (~3M tokens, doesn't fit in context), multi-country, with daily changes → indexed RAG with contextual retrieval (country/version context on every chunk), country filters, and an explicit fallback: index error = visible failure, not `[]`.

## 5. Self-assessment

1. Explain why "monitor the tool's usage" is the last least-privilege option and in which case it is the correct one.
2. Explain why an idempotency key based on `tool_use.id` doesn't prevent the duplicate in trace `tr_8830`, and which key does.
3. Explain what token passthrough is in MCP, what the spec requires, and why the user's SSO doesn't solve it.
4. Explain why a 150k-token corpus that changes weekly usually works better in context with caching than in a vector store, and what changes if it grows to 30M tokens with exact error codes.
5. Explain how you would detect a *silent fallback* in retrieval using metrics that are all green today.

## 6. Resources

- Tool use (concepts, `strict`, `tool_choice`): https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
- Tool search tool (`defer_loading`): https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool
- Programmatic tool calling: https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling
- MCP connector: https://platform.claude.com/docs/en/agents-and-tools/mcp-connector
- Errors and rate limits: https://platform.claude.com/docs/en/api/errors · https://platform.claude.com/docs/en/api/rate-limits
- Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Batch processing: https://platform.claude.com/docs/en/build-with-claude/batch-processing
- Agent Skills: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Managed Agents (tools, permission policies, vaults): https://platform.claude.com/docs/en/managed-agents/overview
- MCP — Security Best Practices (confused deputy, token passthrough, scope minimization): https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices
- MCP — Authorization: https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization
- Anthropic Engineering — Contextual Retrieval: https://www.anthropic.com/engineering/contextual-retrieval
- Anthropic Engineering — Advanced tool use / Effective context engineering: https://www.anthropic.com/engineering/advanced-tool-use · https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Skilljar (*Claude Architect* path): the *Building with the Claude API* courses (tool use, RAG) and *Introduction to Model Context Protocol* / *MCP: Advanced Topics* — ⚠️ Verify in the docs (Partner Academy) the exact current course names.
