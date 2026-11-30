# CCAR-P — Exam Blueprint and Self-Assessment Checklist

> Official source: *Claude Certified Architect – Professional Exam Guide* (Anthropic Partner Academy → Certifications → Architect – Professional).
> This file is **our own English-language summary** for study purposes; when in doubt, the official guide prevails.
> Guide in effect for exams **from Dec 7, 2026: v1.1 (Dec 7)**. Through Dec 6, the November version applies (see the differences at the end).

## Exam facts (v1.1, effective Dec 7, 2026)

| Field | Value |
|---|---|
| Code | CCAR-P |
| Items | 70 (60 scored + 10 unscored, unidentified) |
| Format | Scenario-based, multiple choice / multiple response (each item states how many to select) |
| Time | 120 min (~1.7 min per item) |
| Passing score | 720 on a 100–1,000 scale |
| Price | USD 175 |
| Validity | 12 months; free on-time renewal through an unproctored assessment |
| Retakes | Wait 14 / 30 / 90 days; max. 4 attempts in 12 months |
| Prerequisite | None. The scope of **Architect – Foundations** (CCAR-F) is assumed |

**What it really tests:** reasoning about *other people's artifacts* (diagrams, configs, logs, traces, eval results, code, ADRs, SLAs) under explicit constraints, and choosing the option that resolves the **binding constraint** at the lowest cost to everything else. Answers with "no trade-off" or that depend on the model "behaving well" are usually distractors.

## Domain weights

| # | Domain | Weight | ~Items out of 60 | Module |
|---|---|---|---|---|
| 1 | Solution Design and Architecture | 18% | 11 | [01](../modules/01_solution_design/) |
| 2 | Claude Models, Prompting, and Context Engineering | 13% | 8 | [02](../modules/02_models_prompting_context/) |
| 3 | Integration | 21% | 13 | [03](../modules/03_integration/) |
| 4 | Evaluation, Testing, and Optimization | 17% | 10 | [04](../modules/04_evaluation_testing/) |
| 5 | Governance, Safety, and Risk Management | 16% | 10 | [05](../modules/05_governance_safety/) |
| 6 | Stakeholder Communication and Lifecycle Management | 7% | 4 | [06](../modules/06_stakeholder_lifecycle/) |
| 7 | Developer Productivity and Operational Enablement | 8% | 5 | [07](../modules/07_devprod_enablement/) |

## Objectives by domain + checklist

Check `[x]` when you can **explain the decision and its trade-off out loud without notes**. The ID (`D1.1`…) is the one the question bank uses (`objective`).

### D1 — Solution Design and Architecture (18%)
- [ ] **D1.1 Task Delegation Between Claude and Humans** — split the steps of a process among Claude / human / collaborative, justifying the split by reversibility, impact, and accountability.
- [ ] **D1.2 End-to-End Architecture Evaluation** — evaluate input → processing → output → feedback against scalability, maintainability, and access control; identify **which component fails first** under a given load or trust condition.
- [ ] **D1.3 Architectural Pattern Selection** — choose among workflow, agent, *augmented LLM*, and a Skills-based pattern according to reuse, governance, and risk profile; justify the delegation boundary.
- [ ] **D1.4 Orchestrator and Subagent Decomposition** — review an orchestrator/subagent decomposition against observability and error recovery; spot where task boundaries, flow control, or result synthesis break down.
- [ ] **D1.5 Value-Based Architectural Decisions** — choose the option that maximizes business outcome under a cost ceiling or SLA (pillars: efficiency, transformation, productivity, cost, performance SLAs).
- [ ] **D1.6 Deployment Surface and Agent Runtime Selection** — surface (Anthropic API, Bedrock, Vertex AI, Microsoft Foundry) + runtime (Messages API loop, self-hosted Agent SDK / headless Claude Code, Claude Managed Agents) under data residency, compliance, model availability, and operational ownership; trade-offs in latency, features, hosting, session state, sandboxing, and data custody.

### D2 — Claude Models, Prompting, and Context Engineering (13%)
- [ ] **D2.1 Model Tier Selection** — choose the tier that meets *all* binding constraints (latency, cost, quality) and explain why each alternative fails.
- [ ] **D2.2 System Prompt Diagnosis and Revision** — detect the under-specification causing degraded/inconsistent outputs and choose the revision that bounds scope, format, and behavior without over-constraining.
- [ ] **D2.3 Prompting Technique Selection** — zero-shot, few-shot, prompted reasoning vs. native *thinking*, structured output: the technique that fixes the observed failure without unnecessary token cost.
- [ ] **D2.4 Context Composition and Token Economics** — analyze context composition and caching against token budget and call volume; where to trim without losing relevant information.
- [ ] **D2.5 Cache Breakpoints and Reusable Packaging** — cache breakpoints and modular packaging / Skills so that stable content precedes dynamic content and reuse is maximized.
- [ ] **D2.6 Reasoning Effort and Context Lifecycle** — assign *effort* and choose a context lifecycle strategy (context editing, memory tool, compaction) for long-running agents with latency/accuracy requirements.

### D3 — Integration (21%) ⭐ heaviest domain
- [ ] **D3.1 Least-Privilege Tool Configuration** — which tools to remove, scope down, or replace with a context-efficient access pattern.
- [ ] **D3.2 Authentication and Authorization Posture** — detect credential exposure and privilege escalation; the mitigation for each risk.
- [ ] **D3.3 Relieving the Binding Performance Constraint** — among retrieval depth, model tier, caching, and call pattern, choose the change that relieves the dominant constraint (accuracy or latency) at the lowest cost to the other.
- [ ] **D3.4 Instrumentation and Monitoring Gaps** — what was missing from instrumentation such that a failure went unnoticed, and which monitoring strategy would have caught it.
- [ ] **D3.5 Retrieval Architecture Selection** — pre-built RAG vs. agentic search with tools vs. the full corpus in context; if indexing, the *contextual retrieval* configuration and fallback.
- [ ] **D3.6 Connection Mechanism Selection** — MCP vs. direct API/CLI vs. agent-to-agent handoff based on latency, security, and state.
- [ ] **D3.7 Progressive Discovery vs. Monolithic Context Loading** — when to discover progressively (tool search, Skills, `defer_loading`) vs. load everything up front.
- [ ] **D3.8 Production Reliability Controls** — from traces/throughput: rate limits, retry + backoff, **idempotency for tools with side effects**, fallback routing — without creating duplicate side effects.

### D4 — Evaluation, Testing, and Optimization (17%)
- [ ] **D4.1 Evaluation Coverage Gaps** — which dimension (accuracy, groundedness, latency, cost, safety, security) or which grading objective was missing from the suite.
- [ ] **D4.2 Deriving Evaluations from Business Processes** — which part of the process makes a valid eval for the decision at hand (model change, prompt change, release gate); success criteria derived from the business outcome; a mix of methodologies that covers the deployed distribution.
- [ ] **D4.3 LLM-as-Judge Design and Bias** — correct position bias, verbosity bias, self-preference, or *judge drift* when the judge disagrees with human review.
- [ ] **D4.4 Experimental Design for Configuration Comparison** — an interpretable comparison of two configurations within budget; number of repetitions per case to separate the effect from run-to-run variance.
- [ ] **D4.5 Root-Cause Isolation from Logs and Traces** — prompt vs. retrieval vs. hallucination vs. tool/subagent error vs. unsuitable model; the corrective action.
- [ ] **D4.6 Cost and Latency Optimization** — read telemetry (including cache hit rate) and optimize without breaking the quality floor.
- [ ] **D4.7 Model Version Migration** — given a deprecation schedule and regressions: pin the version, re-tune prompts, re-baseline evals, or postpone.

### D5 — Governance, Safety, and Risk Management (16%)
- [ ] **D5.1 Guardrail Placement** — the control that closes an abuse path without degrading a stated legitimate use.
- [ ] **D5.2 Prompt Injection Surface and Controls** — retrieved documents, tool results, MCP server responses, third-party Skills: controls so that untrusted content is not treated as instructions.
- [ ] **D5.3 Risk Assessment and Ranking** — attack surface, failure modes, token/quota exhaustion, dependency and supply-chain risk; rank by exposure.
- [ ] **D5.4 Human-in-the-Loop Checkpoints** — where to place gates in flows with irreversible or high-impact actions without bottlenecking acceptable-risk paths.
- [ ] **D5.5 Architectural Controls for Compliance Obligations** — residency/surface, retention and ZDR, PII detection/redaction, audit logging, tenant isolation: the set of controls that *evidences* the obligation.
- [ ] **D5.6 Bias Source Identification and Mitigation** — distinguish data bias, prompt *framing* bias, and evaluation-design bias; mitigation according to the source.

### D6 — Stakeholder Communication and Lifecycle Management (7%)
- [ ] **D6.1 Unsupportable Commitments in Requirements and SLAs** — detect the commitment the architecture cannot meet and the requirement clarification or change that resolves it.
- [ ] **D6.2 Architecture Decision Records** — review an ADR that ignores a constraint; make the trade-off and residual risk explicit without over-promising model behavior.
- [ ] **D6.3 Operational Handoff Completeness** — the missing assumption, dependency, or runbook item that would block the receiving team.

### D7 — Developer Productivity and Operational Enablement (8%)
- [ ] **D7.1 Packaging and Distributing Claude Code Workflows** — plugin (skills, hooks, subagents, commands, MCP config), marketplace, and managed settings; what is enforced centrally and what each team decides so that unattended execution is safe.
- [ ] **D7.2 Agent SDK and Claude Code Configuration** — permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`), hooks, subagent definitions, headless/CI operation.
- [ ] **D7.3 Accountability for AI-Generated Code** — the review control that preserves human ownership of generated code.

## Differences: November guide → Dec 7

| Change | Nov 2026 | Dec 7, 2026 |
|---|---|---|
| Items | 63 | 70 (60 scored + 10 unscored) |
| D1 / D3 / D4 / D5 | 17 / 19 / 16 / 14 % | 18 / 21 / 17 / 16 % |
| D6 Stakeholder | **14%** | **7%** |
| D7 DevProd | 7% | 8% |
| Objectives | Generic task list | Concrete skills focused on **analyzing artifacts** and choosing controls |
| Explicit new content | — | Managed Agents, Microsoft Foundry, agent runtimes, effort, context editing / memory / compaction, Claude Code permission modes, plugins/marketplace, idempotency, LLM-as-judge bias, model version migration |

> If you sit the exam **before Dec 7**, increase the weight you give D6 (discovery, communicating trade-offs, SLAs, documentation, lifecycle phases) and reduce D3 somewhat.

## Style of the official sample questions (patterns to internalize)
1. **Identify the binding constraint** (e.g., data residency with existing attestations) and accept the trade-off it imposes (feature lag, owning the runtime). Be wary of "every requirement is met with no trade-off."
2. **Deterministic controls > instructions to the model**: idempotency keys, gates before irreversible actions, removing tools. "Add an instruction to the system prompt" is almost never the right control for a real risk.
3. **Reversibility and stakes decide where the human goes**: gate only before what is irreversible; what is reversible and auditable flows through.
4. **Least privilege = removing capability**, not monitoring it.
5. **Stable content first, dynamic content last** (prefix caching).
6. **Change in the data → look at retrieval first** before the model.
