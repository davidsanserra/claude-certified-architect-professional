# Module 01 — Solution Design and Architecture (18%)

> The domain with the most conceptual weight on the exam: almost every question in the other domains assumes you know **which pattern**, **which human/Claude split**, **which surface**, and **which runtime** fit the constraints. This module trains you to find the **binding constraint** and accept the trade-off it imposes.

## 1. Blueprint objectives covered

| ID | Objective | In one sentence |
|---|---|---|
| D1.1 | Task Delegation Between Claude and Humans | Split steps between Claude / human / collaborative based on reversibility, impact, and *accountability*. |
| D1.2 | End-to-End Architecture Evaluation | Walk input → processing → output → feedback and say **which component fails first**. |
| D1.3 | Architectural Pattern Selection | Workflow vs. agent vs. *augmented LLM* vs. Skills-based pattern, based on reuse, governance, and risk. |
| D1.4 | Orchestrator and Subagent Decomposition | Spot where task boundaries, flow control, and result synthesis break down. |
| D1.5 | Value-Based Architectural Decisions | Maximize the business outcome under a cost or SLA ceiling. |
| D1.6 | Deployment Surface and Agent Runtime Selection | Surface (Claude API, Bedrock, Vertex AI, Microsoft Foundry…) × runtime (Messages API loop, self-hosted Agent SDK / headless Claude Code, Claude Managed Agents). |

## 2. Mind map

```
Business process ──► which steps do I delegate? (D1.1: reversibility · impact · accountability)
        │
        ▼
Is the path predictable? ──► pattern (D1.3: augmented LLM < workflow < agent; Skills = reusable packaging)
        │
        ▼
If there are multiple agents ──► decomposition (D1.4: boundaries · flow control · synthesis · observability)
        │
        ▼
Where does it run? ──► surface × runtime (D1.6: residency, data custody, features, who operates the loop/sandbox)
        │
        ▼
Complete design ──► E2E review (D1.2: what fails first) + value (D1.5: business pillar under cost/SLA)
```

Cross-cutting rule: **the correct option resolves the binding constraint and names what is given up**. "Meets every requirement with no trade-off" is almost always a distractor.

---

## 3. Key concepts

### D1.1 — Task Delegation Between Claude and Humans

**Core idea.** You do not delegate "the easy part" to Claude and "the hard part" to the human. You delegate along three axes:

1. **Reversibility** — can it be undone cheaply and quickly (draft, label, internal ticket) or not (payment issued, email to a customer, deletion, signature)?
2. **Impact / stakes** — the cost of an error to the customer, the business, or third parties.
3. **Accountability** — is there a person who *must* answer legally or contractually (an auditor's signature, a credit decision, a diagnosis)? Accountability **is not delegated**, even when execution is.

**Decision table**

| Reversible | Impact | Named accountability | Split | Typical control |
|---|---|---|---|---|
| Yes | Low | No | **Claude autonomous** | Log + after-the-fact quality sampling |
| Yes | Medium/high | No | **Claude executes, human reviews by sampling/threshold** | Review of cases with risk signals; easy rollback |
| No | Low/medium | No | **Claude proposes, deterministic gate** | Rule-based validation (amount, allowlist) before executing |
| No | High | No / Yes | **Collaborative: Claude prepares, human decides and executes** | Human gate *before* the irreversible effect |
| Any | Any | Yes (signature/regulation) | **Human decides**; Claude assists (summary, evidence, draft) | Record of who approved and on what evidence |

**Nuances the exam rewards**
- The gate goes **right before** the irreversible effect, not at the start of the whole flow (that clogs the reversible steps).
- A "human in the loop" who approves 400 cases/hour without context is *rubber-stamping*: it is not a control. Reduce the volume that reaches the human (thresholds, rules) and give them the evidence.
- Reversibility can be **designed**: turning "send" into "save to drafts" or "payment" into "payment proposal" moves a step into a cheaper row.

**Common distractors**
- "Let Claude do everything and add to the system prompt that it should be careful with large amounts" (non-deterministic control).
- "Human review of every step" (over-gating; destroys the value without reducing the real risk).
- "Claude decides whether the case is high-risk and only then asks for approval" when risk classification can be done by rule (amount, customer type).

### D1.2 — End-to-End Architecture Evaluation

**Core idea.** Walk the complete flow and, for each stage, ask: what happens at 10× load? With a lower-trust user? When the data changes? Who can read what?

| Stage | Evaluation question | What usually fails first |
|---|---|---|
| Input | Who can send what? Are size/type validated? | Huge documents that blow up the context; untrusted content treated as instructions |
| Retrieval / context | Is the permission filter applied *before* retrieval? | Shared index without per-tenant ACLs → cross-customer leakage |
| Processing (model) | Rate limits (RPM/ITPM/OTPM) vs. the peak? Serial calls? | Workspace **rate limit / quota** at peak; accumulated latency from sequential calls |
| Tools | Idempotent? Timeouts? Per-user credentials or one global key? | Side-effecting tool without an idempotency key → duplicates on retry |
| Output | Guaranteed format (structured outputs)? Validation before the effect? | Brittle free-text parsing |
| Feedback | Is there a quality signal in production? Does it flow back into the eval? | No feedback loop → silent degradation after a data or model change |
| Cross-cutting | Traces, cost per request, prompt/model version | No way to know what changed when quality drops |

**How to answer "what fails first"**: look for the **shared, fixed-limit** resource on the critical path (API quota of a single workspace, a single service key, an unpartitioned index, a human reviewer with fixed capacity). Under load, the bottleneck is rarely "the model gets dumber"; it is throughput, quota, or the human reviewer.

**Common distractors**
- Switching to a more capable model when the problem is quota, serialization, or permissions.
- "Add caching" when the prefix is not stable (there will be no cache hits).
- Proposing horizontal scaling of your own service when the limit is the provider quota.

### D1.3 — Architectural Pattern Selection

**Core idea** (vocabulary from Anthropic's *Building effective agents*): start with the simplest thing that works; add autonomy only when the path cannot be predicted.

- **Augmented LLM**: one (or a few) model calls with retrieval, tools, and/or memory; no autonomous multi-step loop.
- **Workflow**: **code** defines the path (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer). Predictable, testable, auditable.
- **Agent**: the **model** decides the steps and tool use in a loop until the goal is met. For open-ended problems where the number and order of steps are unknown.
- **Skills-based pattern**: package instructions + scripts + resources into `SKILL.md` folders that load through *progressive disclosure* (the description is always in context; the full content only when relevant). It is an **orthogonal** axis: an agent or an augmented LLM can use Skills. You choose it for **reuse and governance** (version, distribute, and review procedural knowledge once for many teams).

**Decision table**

| Situation | Pattern | Why | What it costs |
|---|---|---|---|
| Single well-defined task (classify, extract, summarize) with supporting data | **Augmented LLM** | Minimal latency and cost; easy to evaluate | Does not work if you must iterate with the environment |
| Known steps, fixed order, audit requirements | **Workflow** | Flow control in code = deterministic, easy gates | Rigid when facing unforeseen cases |
| Steps unknown up front, exploration (investigate an incident, refactor) | **Agent** | The model adapts the plan to what it finds | Variable cost/latency; needs limits, a sandbox, and observability |
| The same procedure (e.g., "how to write an audit report") is used by 6 teams and several surfaces | **Skills** (on top of whichever pattern applies) | One versioned, reviewable artifact, loaded on demand | Governance of the Skills supply chain; availability per surface |
| High risk + irreversible steps | **Workflow** (or an agent enclosed in a workflow with gates) | The delegation boundary lives in code, not in the prompt | Less flexibility |

**Justifying the delegation boundary**: the question is not "can Claude do it?" but "who controls the next step: the code or the model?". The higher the risk, the more steps the code controls.

**Common distractors**
- "Use a multi-agent system" for a problem that is a 3-category routing task.
- Confusing Skills with tools (a Skill is packaged knowledge/procedure; a tool is an action capability).
- Choosing an agent "because it is more powerful" without mentioning step limits, budget, or a sandbox.

### D1.4 — Orchestrator and Subagent Decomposition

**Core idea.** An orchestrator hands subtasks to subagents, each with its own context, and then synthesizes. Advantage: parallelism and a clean context per subtask. Risk: every boundary is a point where information is lost.

**Where it fails (diagnostic table)**

| Failure point | Symptom in traces/outputs | Architectural fix |
|---|---|---|
| Overlapping or gapped **task boundaries** | Two subagents do the same thing; one aspect is covered by nobody | Explicit partitioning (by document, by source, by question) + coverage checklist in the orchestrator |
| **Insufficient context** when delegating | The subagent "guesses" the goal or the format | Delegation brief: goal, success criteria, output format, what NOT to do |
| Unbounded **flow control** | Loops, endless re-delegation, runaway cost | Max steps/turns, per-subagent budget, stop condition in code |
| Free-text **result synthesis** | The orchestrator "smooths over" conflicts, loses the source, turns "not found" into "compliant" | **Structured handoff** (schema: `status`, `findings[]` with evidence/source, `missing_info[]`) and a synthesis step that handles `status != ok` explicitly |
| **Error recovery** | A subagent fails and the final result does not reflect it, or everything is retried | Per-subtask state, retry only the subtask, partial result flagged as partial |
| **Observability** | Nobody knows which subagent produced a claim | Trace ID per subtask, log the input/output of every handoff, cost per subagent |
| **Duplicate side effects** | Two subagents execute the same side-effecting action | Only the orchestrator (or a single owner) executes side effects; idempotency keys |

**Common distractors**
- "Tell the orchestrator in the prompt to be careful when summarizing" instead of changing the handoff contract.
- Adding more subagents when the failure is in synthesis.
- Using a bigger model as the orchestrator without changing the result format.

### D1.5 — Value-Based Architectural Decisions

**Core idea.** The architect chooses the option that **maximizes the business outcome** while respecting a ceiling (cost or SLA). The blueprint pillars:

| Pillar | Business question | Typical metric | Architectural levers |
|---|---|---|---|
| **Efficiency** | Can we do the same with less effort/time? | Cycle time, % automated | Workflow + automate what is reversible; human only on exceptions |
| **Transformation** | Can we do something that used to be impossible? | New products/services, coverage | Agents, full-corpus analysis, new experiences |
| **Productivity** | Do people get more done? | Output per person, adoption | Embedded assistants, Claude Code, shared Skills |
| **Cost** | How much does each outcome cost? | Cost per resolved case (not per token) | Model tier, prefix caching, batch for non-urgent work, effort |
| **Performance SLAs** | Do we meet the promised latency/availability? | p95 latency, availability, throughput | Streaming, fast models, parallelization, queues, fallback |

**Decision table under a ceiling**

| Binding constraint | Option that usually wins | Why |
|---|---|---|
| Strict cost ceiling, no immediacy requirement | Batch processing (Message Batches where available) + the lowest model tier that passes the eval | Same outcome, lower unit cost |
| Interactive latency SLA | Fastest model that passes the eval, streaming, low effort, cached prefix | Latency is the constraint; quality only has to "pass the threshold" |
| Regulated minimum quality | The tier that passes the threshold even if it costs more; save elsewhere (caching, batch) | Dropping below the threshold destroys the value |
| Highly variable volume | Queue-based architecture with defined degradation | Avoids breaking the SLA at peaks |

**Common distractors**
- Optimizing cost per token instead of cost per outcome (a cheaper model that needs 3 retries and human review can end up more expensive).
- Choosing "the most capable" when the eval shows a lower tier already passes the threshold.
- Promising "transformation" value without a baseline metric that allows you to prove it.

### D1.6 — Deployment Surface and Agent Runtime Selection

**Core idea.** These are **two separate decisions**:
1. **Surface** (where the model is served and who operates it): determines residency, data custody, billing/IAM, and model and feature availability.
2. **Agent runtime** (who runs the loop and the tools): determines how much you operate, where session state lives, and where the sandbox runs.

> ⚠️ **Snapshot Nov 2026** based on the per-platform availability table in the Claude docs. Availability changes often: **⚠️ Verify in the docs** (platform.claude.com) before deciding. On the exam, what matters is the *pattern*: third-party-operated surfaces usually **lag** on new features, and some runtimes exist only on Anthropic-operated surfaces.

#### Surfaces

| Surface | Who operates it | What it provides | What it costs |
|---|---|---|---|
| **Claude API** (1P, Anthropic) | Anthropic | All features first (including betas), `inference_geo` (`us`/`global`), Managed Agents, Message Batches, Files API | Data processed on Anthropic infrastructure; Anthropic's own IAM/billing |
| **Claude Platform on AWS** | Anthropic (via AWS) | Same-day parity with the Claude API + IAM/SigV4 and AWS Marketplace billing | It is not Bedrock: it does not inherit Bedrock's own attestations/controls |
| **Amazon Bedrock** | AWS | Data and controls inside the customer's AWS ecosystem; existing attestations and contracts with AWS | **Subset** of features and its own model schedule (e.g., no Managed Agents, Message Batches API, Files API, Agent Skills via the Messages API, web fetch, or server-side code execution per the table) |
| **Claude Models on Google Cloud (Anthropic managed)** | Anthropic (via Google Cloud) | Claude API with Google Cloud IAM and billing; Managed Agents available (beta) | Creates a **new Anthropic organization** (does not inherit workspaces, ZDR, or resources); `global` location |
| **Vertex AI (Google managed)** | Google | Google regional/multi-region endpoints, Google Cloud controls | Subset of features (no Managed Agents, Files API, Message Batches API…); its own format and schedule |
| **Microsoft Foundry** | Microsoft / Anthropic depending on deployment | Azure procurement and governance | Several features (Skills, code execution, Files API) only on *Hosted on Anthropic* deployments; *Hosted on Azure* returns 400. No Managed Agents per the table — ⚠️ Verify in the docs |

**Snapshot of features that often decide questions** (Yes / beta / No; Nov 2026, ⚠️ Verify in the docs):

| Feature | Claude API | Bedrock | Vertex AI | Foundry |
|---|---|---|---|---|
| Messages, tool use, structured outputs, caching | Yes | Yes | Yes | Yes |
| Managed Agents (and self-hosted sandboxes) | beta | No | No | No |
| Message Batches API | Yes | No | No | No |
| Files API / Agent Skills in the Messages API / code execution | Yes | No | No | *Hosted on Anthropic* only |
| MCP connector | beta | No | No | beta |
| `inference_geo` (inference residency) | Yes | No | No | No |
| Compaction / context editing | beta | beta | beta | beta |

(Bedrock and Vertex have their own regional and batch mechanisms; the table refers to **Claude API** features on that surface.)

#### Agent runtimes

| Runtime | Who runs the loop | Where tools run | Session state | Fits when… | Cost/risk |
|---|---|---|---|---|---|
| **Your own Messages API loop** (or the SDK tool runner) | Your code | Your infrastructure | You store it (message history) | Workflow or simple agent; maximum portability across surfaces; full control | You build and operate everything: retries, compaction, sandbox, observability |
| **Self-hosted Agent SDK / headless Claude Code** | Your process, with Anthropic's harness | Your infrastructure (container/VM you isolate) | Local/in your storage | You need the Claude Code harness (file tools, subagents, hooks, permission modes) **and** must stay on your surface (e.g., Bedrock/Vertex/Foundry) or network | You operate hosting, sandbox, scaling, and updates; server-side API features may not exist on your surface |
| **Claude Managed Agents** (beta) | Anthropic's orchestration | Anthropic *cloud* container, or a *self-hosted sandbox* in your infra (the loop stays at Anthropic) | On the platform (sessions, events, versioned agents) | Long-running agents without a platform team; agent versioning, per-session budgets, credential vaults, memory stores | Anthropic-operated surfaces only (Claude API, Platform on AWS, Google Cloud Anthropic-managed); beta; tool data passes through Anthropic's control plane even with a self-hosted sandbox |

#### Trade-offs by dimension

| Dimension | Own loop | Self-hosted Agent SDK | Managed Agents |
|---|---|---|---|
| **Latency** | Lowest possible; you decide parallelism and streaming | Similar to your own loop + harness overhead | Adds the hop to managed orchestration; container provisioning per session |
| **Features / lag** | Those of the chosen surface | Those of the chosen surface (on Bedrock/Vertex, lag vs. the Claude API) | The newest, but only on Anthropic surfaces |
| **Hosting** | Yours | Yours | Anthropic's (except a self-hosted sandbox) |
| **Session state** | You (DB, queues) | You (harness files/DB) | Platform (persistent sessions, stream reconnection) |
| **Sandboxing** | You build it | You build it (container + harness permissions) | Managed container or your *self-hosted* worker (outbound-only) |
| **Data custody** | Maximum: everything in your infra + surface | High: your infra + surface | Prompts, events, and tool results at Anthropic; with a self-hosted sandbox, the file system and egress stay in your environment |
| **Residency** | That of the surface (Bedrock/Vertex region; `inference_geo` on the Claude API) | Same as your own loop | `inference_geo` set on the agent's `model` (`us`/`global`), validated on every turn |

**How to reason through a D1.6 question**
1. Find the **non-negotiable** constraint (residency with existing attestations, "there is no platform team", "must be on Azure", "needs beta feature X").
2. Eliminate the combinations that violate it (e.g., if everything must stay on Bedrock → Managed Agents is out).
3. Among the survivors, choose the one that minimizes what the customer has to operate, and **name the trade-off** (feature lag, operating the runtime, new organization…).

**Common distractors**
- "Use Managed Agents on Bedrock" (a combination that does not exist per the current table).
- Confusing Claude Platform on AWS with Bedrock, or Claude on Google Cloud (Anthropic managed) with Vertex AI.
- "Self-hosted sandbox = data never leaves" (the loop and the tool results still pass through Anthropic).
- Choosing your own loop "for control" when the customer has nobody to operate it and no constraint requires it.

---

## 4. Case study — "Atlántica Claims" (insurer)

**Context.** An insurer with 40,000 home-damage claims per month. It wants a system that reads the customer's claim report + photos + policy, verifies coverage, proposes an amount, and communicates the resolution. Stated constraints:

- R1. All of its customer data workloads are on **AWS**, with current audit attestations **on Amazon Bedrock** and its AWS account; the risk committee will not approve another surface this year.
- R2. Settlements > €3,000 require the signature of a licensed loss adjuster (industry regulation).
- R3. Business goal: cut the average resolution time from 9 days to 2 without increasing the cost per claim.
- R4. Small platform team (3 people) but experienced with containers on AWS.

**Artifact: vendor's v0 proposal**

```text
[Customer portal] ──► [Orchestrator = Claude Managed Agents (Claude API)]
                        ├─► "coverage" subagent  → free text: "looks covered..."
                        ├─► "photos" subagent    → free text: "damage is consistent..."
                        └─► "amount" subagent    → free text: "around €2,800-3,400"
                     Orchestrator summarizes and calls tool `issue_payment(amount)`
                     and tool `send_customer_email(text)`.
Human review: "the system prompt says to escalate to the adjuster when in doubt".
Monitoring: application logs.
```

**Worked resolution**

| Problem in v0 | Objective | Fix |
|---|---|---|
| Managed Agents runs on Anthropic surfaces; violates R1 (custody/attestations on Bedrock) | D1.6 | Keep **Bedrock** as the surface. Runtime: **self-hosted Agent SDK in containers in their AWS account** (R4 makes it viable) or a custom workflow with the Messages API on Bedrock. Accepted trade-off: feature lag vs. the Claude API and operating the runtime. |
| The R2 gate depends on the prompt ("when in doubt") | D1.1 | **Deterministic** gate in code: `amount > 3000` → case goes to the adjuster queue with the evidence; `issue_payment` does not exist for the agent, only `propose_payment`. |
| The customer email is irreversible and the agent sends it | D1.1 | Claude drafts; the send is triggered by the workflow after approval (or automatically only for low-amount resolutions already approved by rules). |
| Subagents return free text → the orchestrator cannot detect "no evidence" or ranges that cross the threshold (2,800–3,400) | D1.4 | Handoff with a schema: `{status, findings[{claim, evidence, source}], missing_info[], amount_min, amount_max}`; if `amount_max > 3000` → adjuster. |
| The process is predictable (read → verify → appraise → decide) | D1.3 | **Workflow** (parallelization + gate), not an autonomous agent; the agent only adds value in the open-ended verification of photos/documents. The appraisal procedure is packaged as a Skill if it is reused in other lines (auto, health) and the surface supports it; on Bedrock, as versioned instructions in the repo. |
| Month-end peak and Bedrock quota not evaluated; no feedback | D1.2 | The first thing to fail at peak is the **model quota** (and the adjuster queue). Priority queues, per-subagent limits, and adjuster feedback (accepted/modified) feeding the eval. |
| Value | D1.5 | Main pillar is **efficiency** (cycle time); measure cost per resolved claim, not per token. Below-threshold claims without issues flow through on their own; the adjuster only sees > €3,000 or `missing_info`. |

**v1 architecture**

```mermaid
flowchart LR
  A[Portal] --> Q[SQS queue]
  Q --> W[Custom workflow in AWS containers\nAgent SDK / Messages API on Bedrock]
  W --> C[Coverage subtask]
  W --> F[Photos subtask]
  W --> I[Appraisal subtask]
  C & F & I -->|Schema-bound JSON| S[Deterministic synthesis]
  S -->|amount_max <= 3000 and no missing_info| P[propose_payment + draft email]
  S -->|everything else| H[Licensed adjuster queue]
  P --> R[Business rules → idempotent execution]
  H --> R
  R --> FB[Adjuster feedback → eval set]
```

---

## 5. Self-assessment

1. Explain why "having a human review everything" can *worsen* risk control in a flow of 5,000 cases/day.
2. Explain why a workflow with gates in code is preferable to an autonomous agent when there is an irreversible payment on the path, even if the agent has a better accuracy rate on the eval.
3. Explain what information is lost when subagents return free text and how a handoff schema with `status` and `missing_info` changes the synthesis.
4. Explain why "Managed Agents with a self-hosted sandbox" does not by itself satisfy a requirement that "no customer data leaves our cloud account".
5. Explain how you decide between a cheaper model tier and a more capable one when the goal is cost per resolved claim under a 2-day SLA.

---

## 6. Resources

- Building effective agents (Anthropic Engineering): https://www.anthropic.com/engineering/building-effective-agents
- Features overview / availability: https://platform.claude.com/docs/en/build-with-claude/overview
- Managed Agents overview: https://platform.claude.com/docs/en/managed-agents/overview
- Self-hosted sandboxes: https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes
- Multiagent orchestration (Managed Agents): https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration
- Claude in Amazon Bedrock: https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock
- Claude Platform on AWS: https://platform.claude.com/docs/en/build-with-claude/claude-platform-on-aws
- Claude Models on Google Cloud (Anthropic managed): https://platform.claude.com/docs/en/build-with-claude/claude-models-on-google-cloud/anthropic-managed
- Agent Skills: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- Rate limits: https://platform.claude.com/docs/en/api/rate-limits
- Agent SDK and headless Claude Code: https://code.claude.com/docs (*Agent SDK* and *Headless mode* sections; ⚠️ verify the exact path)
- Skilljar (Anthropic Academy), *Claude Architect* path: courses on the Claude API, Agent Skills, MCP, and Claude Code — ⚠️ verify the exact current course names in the path.
