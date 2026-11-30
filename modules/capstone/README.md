# Capstone · Design, Build, and Defend a Production Claude Solution

The official guide recommends that you *"design and deliver at least one end-to-end Claude solution in production"*. This capstone is that practice on a small scale: it covers all 7 domains and produces the same **artifacts the exam puts in front of you** (diagrams, configs, ADRs, traces, eval results, handoff packages).

## The case: "Insurance Claims Assistant" (fictional)

A European insurer wants an assistant that:
- Reads claims (PDFs + emails) and the applicable policy.
- Proposes a resolution (covered / not covered / needs an adjuster) with citations to the policy.
- Can **request documentation** from the customer (email) and **issue payments < €500** automatically; above that, human approval is required.

Constraints (choose which ones to turn on; they change the correct architecture):
1. Customer data with an **EU residency** obligation and audit requirements.
2. 4,000 claims/day, p95 initial response time < 30 s.
3. The platform team does **not** want to operate agent session state.
4. Inference budget: €0.15/claim.
5. Policies change every quarter; there are 1,200 policies of ~15 pages each.

## Deliverables (each mapped to domains)

| # | Deliverable | Domains | Format |
|---|---|---|---|
| 1 | Claude / human / collaborative delegation matrix per step | D1.1, D5.4 | table |
| 2 | End-to-end diagram + chosen pattern (workflow vs. agent vs. Skills) and why | D1.2, D1.3, D1.4 | mermaid |
| 3 | Surface + runtime decision under the active constraints | D1.6 | **ADR** (template in module 06) |
| 4 | Model selection(s) and effort per step, with calculated cost per claim | D2.1, D2.4, D2.6, D1.5 | spreadsheet or table |
| 5 | System prompt + caching strategy (what is stable, where the breakpoints go) | D2.2, D2.5 | `prompts/` |
| 6 | Policy retrieval architecture (RAG vs. agentic search vs. full context) | D3.5, D3.3 | short ADR |
| 7 | Least-privilege tool inventory + on-behalf-of auth | D3.1, D3.2 | config JSON |
| 8 | Payment reliability controls (idempotency, retries, fallback) | D3.8 | code |
| 9 | Eval suite derived from the business process + calibrated judge | D4.1–D4.4 | `evals/` |
| 10 | Threat model: injection surface (PDFs, emails) and controls | D5.1–D5.3 | ranked risk table |
| 11 | Obligation → control map (residency, retention, PII, audit) | D5.5 | table |
| 12 | Observability dashboard: which metrics and alerts | D3.4, D4.6 | list |
| 13 | Revised proposed SLA (what you **cannot** promise) | D6.1 | markdown |
| 14 | Handoff package + runbook | D6.3 | markdown |
| 15 | Claude Code plugin for the team that will maintain the system | D7.1, D7.2 | folder |

## Suggested minimal implementation (optional but recommended)
- A 3-step pipeline with the Messages API: structured extraction → policy retrieval → decision with citations.
- A simulated `issue_payment` tool with an idempotency key and a human gate > €500.
- 20 eval cases (10 realistic synthetic + 10 adversarial with injection in the PDF).

## Defense (the closest thing to the exam)
Ask Claude to act as a **hostile reviewer** of your artifacts 3, 6, 10, and 13: have it find the constraint they don't cover. If it finds something you can't rebut by citing a constraint, go back to the corresponding module.
