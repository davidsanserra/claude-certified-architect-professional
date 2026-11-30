# Module 06 — Stakeholder Communication and Lifecycle Management (7%)

> A small domain in the Dec 7 guide (7%, ~4 items), but it was **14%** in the November guide. If you sit the exam before Dec 7, also study section 3.4. The questions are almost always **artifact reviews**: an SLA, an ADR, or a handoff package with a flaw you have to find.

## 1. Blueprint objectives covered

| ID | Objective | In one sentence |
|---|---|---|
| D6.1 | Unsupportable Commitments in Requirements and SLAs | Spot the commitment the architecture cannot meet and the clarification/change that resolves it. |
| D6.2 | Architecture Decision Records | Review an ADR that ignores a constraint; make the trade-off and residual risk explicit **without overpromising** model behavior. |
| D6.3 | Operational Handoff Completeness | Find the missing assumption, dependency, or runbook item that would block the receiving team. |
| (Nov) | Discovery, trade-offs, expectations/SLAs, lifecycle | Content from the November guide (section 3.4). |

## 2. Mind map

```
Structured discovery ─► measurable requirements ─► supportable SLAs/SLOs (D6.1)
          │                                          │
          ▼                                          ▼
   Design decisions ─► ADR with trade-off + calibrated residual risk (D6.2)
          │
          ▼
   Handoff to operations ─► complete runbook: model version, evals, prompts, quotas,
                            secrets, alerts, escalation, fallback, budget (D6.3)
          │
          ▼
   Monitoring ─► iteration (back to discovery when data, model, or business change)
```

Common thread: **an LLM system is probabilistic and depends on a provider and on model versions that get deprecated**. Any commitment, decision, or handoff that ignores this is wrong.

---

## 3. Key concepts

### 3.1 D6.1 — Unsupportable Commitments in Requirements and SLAs

**Core idea.** A commitment is supportable if (a) it can be **measured**, (b) it depends on something **you control** or that the provider **contractually guarantees**, and (c) it has **defined behavior when it is not met** (degradation, fallback, credit).

**Checklist — commitments an LLM architecture CANNOT make as written**

| # | Typical commitment | Why it is not supportable | Supportable rewording |
|---|---|---|---|
| 1 | "Same question ⇒ same answer, word for word" | Generation is not deterministic; on current models you cannot even set `temperature`/`top_p` | "Same **format** guaranteed (structured outputs) and the same **decision** in ≥ X% of the consistency eval set; decisions are logged with the evidence used" |
| 2 | "100% accuracy" / "zero hallucinations" | No model guarantees it | "≥ 96% on eval set v3 (n=500, expert-reviewed), measured on every release; cases that fail validation → human review" |
| 3 | "p99 < 1 s" on a surface/quota you do not control | Latency depends on the provider, the model, effort, input/output size, and shared quota | "p95 < X s **measured at our edge** for inputs < N tokens; above that, asynchronous response; if the provider degrades, documented fallback" |
| 4 | "The model will never say Y" (behavioral guarantee) | Instructions reduce the probability, they do not eliminate it | "Layered controls (output validation, classifier, human review for category Z) with a failure rate measured on a red-team set" |
| 5 | "We will use model X unchanged for the 5 years of the contract" | Models are deprecated and retired on the provider's schedule | "Version pinned per release; planned migration with re-evaluation before each retirement date" |
| 6 | "Fixed monthly cost regardless of volume" | Cost is per token and depends on volume, length, and retries | "Monthly budget with alerts at 70/90%, a hard limit, and defined behavior when it is reached" |
| 7 | "Data never leaves region R" without verifying the surface | Residency depends on the surface, region, server-side features used, and retention | "Surface S in region R; features that process elsewhere (e.g., server-side tools) disabled; verified with the provider" |
| 8 | "100% availability" | You depend on an external provider with its own SLA | "Availability ≤ the provider's minus your own chain; degraded mode defined" |
| 9 | "Complies with regulation N" (because the model does it right) | Compliance is evidenced by controls (logs, retention, review), not by the model | "Controls C1…Cn that evidence the obligation; compliance owner: role R" |

**Watch out for false positives** (commitments that **are** supportable):
- "Every output is valid JSON per the schema" → supportable with **structured outputs** (guarantees format, not truthfulness).
- "Every denial goes through a human before it is communicated" → supportable with a **gate in code**.
- "If the provider does not respond within 10 s, the user gets 'we will review this within 24 h'" → supportable: it is your own behavior.

**Common distractors**
- "Add 'always answer the same way' to the system prompt" as a way to meet commitment 1.
- Moving to a more capable model to "guarantee" 100%.
- Accepting the commitment and "monitoring" for breaches.

### 3.2 D6.2 — Architecture Decision Records

**Core idea.** A good ADR lets someone, a year from now, understand **which constraint was binding**, **what was rejected and why**, **what was given up**, and **when the decision must be revisited**. Typical flaws on the exam: it ignores a constraint (residency, data custody, operations), lists no alternatives, has no residual risk, or **states model behavior as fact**.

**ADR template (for systems with Claude)**

```markdown
# ADR-NNN: <decision in one sentence>
Status: Proposed | Accepted | Superseded by ADR-MMM      Date:      Deciders:

## Context
Business problem, volume, users, data involved (classification).

## Constraints (mark the binding one)
- [BINDING] e.g., custody: customer data must remain in <surface/account>.
- Latency / cost / available team / compliance / model or feature availability.

## Options considered
| Option | Meets binding constraint | Pros | Cons |

## Decision
What is chosen and what it rests on (evidence: eval, PoC, dated provider docs).

## Accepted trade-offs
What is explicitly given up (e.g., feature lag, operating the runtime, higher cost per case).

## Assumptions about model behavior (calibrated)
- "On eval set v2 (n=300, Oct 2026 data), model M@version scored 94% (CI ±3%)."
- Conditions under which it has NOT been measured (languages, length, document types).

## Residual risk
| Risk | Likelihood/impact | Mitigation | Owner | Detection signal |

## Review triggers
Model deprecation date, eval drops below threshold, regulatory change, feature leaves beta, cost > X.

## Consequences
For operations, security, cost, and dependent teams.
```

**Overpromising vs. calibrated language**

| ❌ Overpromises | ✅ Calibrated |
|---|---|
| "Claude does not hallucinate with structured outputs" | "Structured outputs guarantees valid JSON per the schema; content accuracy is measured with eval X (94%)" |
| "The agent will always escalate doubtful cases" | "Cases with amount > U or missing fields are escalated by a rule in code; the rest are sampled at 5%" |
| "Guaranteed 99% accuracy" | "99% on eval set v3; re-measured before every model/prompt change" |
| "Managed Agents is secure by design" | "The managed sandbox isolates execution; tool results pass through the provider's control plane (residual risk accepted by …)" |

**Common distractors**
- "Add a note to the ADR that the model will be supervised" (does not make the trade-off explicit).
- Changing the decision without documenting the constraint that drove it.
- Removing the residual risk "because it is mitigated" (mitigation reduces risk, it does not eliminate it).

### 3.3 D6.3 — Operational Handoff Completeness

**Core idea.** The receiving team must be able to **operate, diagnose, change, and shut down** the system without the team that built it. What blocks most in LLM systems is what does not exist in classic software: the model version and its retirement date, an eval suite with thresholds, a prompt registry, provider quotas, and fallback behavior.

**Handoff checklist / runbook template**

| Block | Must include | Without it, the receiving team cannot… |
|---|---|---|
| **Model** | Exact ID per component, surface/region, known **deprecation/retirement date**, migration plan | Know when it will break or plan the migration |
| **Eval suite** | Where it lives, how to run it, **acceptance thresholds** per metric, when it is mandatory (release gate, model/prompt change) | Decide whether a change is safe |
| **Prompts and configuration** | Versioned registry (prompt, tools, schemas, effort, parameters), who approves changes | Reproduce a behavior or roll back |
| **Rate limits / quotas** | Tier/quotas per workspace (RPM, ITPM, OTPM), expected peaks, how to request an increase | Anticipate the first failure under load |
| **Secrets and identity** | Where credentials live (secrets manager), rotation, least privilege, who has console access | Rotate a compromised key without taking down the service |
| **Monitoring** | Dashboards (p50/p95 latency, errors by type, refusal rate, human escalation rate, cost/day, cache hits) **and alerts with a threshold and a recipient** | Find out about a failure before the customer does |
| **Escalation / on-call** | Rotation, severities, provider contacts and support channel, business owner | Know whom to call at 3 a.m. |
| **Fallback** | Behavior on provider error/timeout/429/529, refusals, exhausted quota; degraded mode; kill switch | Keep the service running when the provider fails |
| **Cost** | Monthly budget, cost per case, alerts, hard limits, and what happens when they are reached | Avoid a surprise bill or an unplanned cutoff |
| **Data** | Retention, location of logs with PII, who can read traces | Respond to an audit or a deletion request |
| **Assumptions and dependencies** | External services, MCP servers, retrieval indexes and how they are updated | Diagnose whether a failure is in the model, the data, or a dependency |

**Common distractors**
- "Add more architecture documentation" when a specific operational item is missing (threshold, alert, date).
- Proposing to "monitor quality" with no threshold or alert recipient.
- Considering "we use the latest-model alias" sufficient (it is not a pinned version; it changes without re-evaluation).

### 3.4 November guide content (14%): discovery, trade-offs, expectations, and lifecycle

**Structured discovery — minimum questions**

| Block | Questions |
|---|---|
| Business outcome | Which metric improves? What is today's **baseline**? What is moving it by 1 point worth? |
| Volume and shape | Cases/day, peaks, input size, languages, channels |
| Data | Classification (PII, health, financial), where it lives, residency, retention, who owns it |
| Risk | Which steps are irreversible? Cost of an error? Who holds named accountability? |
| Integration | Source/target systems, authentication, who operates what |
| Operations | Who will operate it? Platform capacity? Support hours? |
| Success | Measurable acceptance criterion and **how it will be measured** (eval set, pilot, A/B) |
| Constraints | Budget, deadlines, mandatory surface/cloud, compliance |

**Communicating trade-offs**
- Present **options** (2-3), not a lone recommendation; for each: what it meets, what it costs (money, latency, operations), what risk remains.
- Give **ranges and sources** ("cost per case USD 0.03-0.05 based on the 500-case pilot"), not false point estimates.
- Make **what is given up** explicit ("choosing Bedrock means waiting for features that already exist on the Claude API").

**Aligning expectations and SLAs**
- Distinguish an **SLA** (contractual commitment with consequences) from an **SLO** (internal target) and from a **quality metric** (measured in evals).
- Agree on **degradation**: what happens when it is not met (queue, human, message).
- Review commitments against the 3.1 checklist before they reach a contract.

**Lifecycle phases (entry/exit criteria)**

| Phase | Entry | Exit (deliverable) |
|---|---|---|
| Discovery | Business problem and sponsor | Measurable requirements, baseline, constraints, risks, success criterion |
| Design | Approved requirements | Architecture + ADRs + initial eval set + cost estimate |
| Build / pilot | Approved design | System that passes eval thresholds, and a pilot with real users |
| Handoff | Accepted pilot | Complete runbook (3.3), training, formal acceptance by the receiving team |
| Monitoring | Production | Dashboards + alerts + user feedback flowing into the eval |
| Iteration | Change signal (data, business, model deprecation, regression) | New evaluated version; updated ADR; return to the appropriate phase |

---

## 4. Case study — "Meridiano Insurance policy assistant"

The three artifacts in [`artifacts/`](artifacts/) belong to this case:

- [`discovery_notes_sla_draft.md`](artifacts/discovery_notes_sla_draft.md) — discovery notes and draft SLA.
- [`adr_007_runtime_flawed.md`](artifacts/adr_007_runtime_flawed.md) — runtime selection ADR.
- [`handoff_package_incomplete.md`](artifacts/handoff_package_incomplete.md) — handoff package to operations.

**Summary resolution** (the full one, with the answer key, is in `lab.py`):

1. **SLA (D6.1)**: promises identical answers, 100% accuracy, p99 < 800 ms on a shared surface, a fixed cost, and a 4-year model freeze. The JSON-format and human-review-of-denials commitments **are** supportable. Resolution: reword with an eval set, percentiles measured at the edge, a budget with alerts, and a model migration plan.
2. **ADR (D6.2)**: chooses Managed Agents on the Claude API, ignoring that the discovery notes pin data custody to the customer's AWS account on Bedrock; states "Claude makes no extraction errors with structured outputs"; no alternatives, no residual risk, no review triggers, no mention that it is beta. Resolution: explicit binding constraint → self-hosted runtime on Bedrock, trade-off (feature lag, operating the runtime), and residual risk with an owner.
3. **Handoff (D6.3)**: the classifier uses Claude Sonnet 4.5, which is **deprecated** (on the Claude API it retires on Nov 30, 2026; Bedrock sets its own schedule, and the handoff documents neither the exact ID nor the date); the main model is "the latest available" on every deployment; eval suite without thresholds; prompts in the code without versioning; no quotas, no alerts, no on-call, no fallback, and no budget; the API key lives in a `.env` file on a personal server.

---

## 5. Self-assessment

1. Explain why "output in valid JSON" is a supportable commitment and "correct output" is not, as such.
2. Explain what makes a latency commitment supportable when the model is served by a third party.
3. Explain the difference between mitigating a risk and eliminating it, and why an ADR must keep the residual risk.
4. Explain why a model's retirement date is a **blocking** item in a handoff and not "additional documentation".
5. Explain which deliverable closes each lifecycle phase and which signal sends you back from monitoring to discovery.

---

## 6. Resources

- Models overview (IDs, status, retirements): https://platform.claude.com/docs/en/about-claude/models/overview
- Model deprecations: https://platform.claude.com/docs/en/about-claude/model-deprecations (⚠️ verify the path)
- Migration guide: https://platform.claude.com/docs/en/about-claude/models/migration-guide
- Rate limits: https://platform.claude.com/docs/en/api/rate-limits
- Structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- Usage & cost API: https://platform.claude.com/docs/en/manage-claude/usage-cost-api
- Reduce latency: https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency
- Errors (429/529, refusals): https://platform.claude.com/docs/en/api/errors
- Skilljar (Anthropic Academy), *Claude Architect* path: modules on deployment and operations — ⚠️ verify the exact current names.
