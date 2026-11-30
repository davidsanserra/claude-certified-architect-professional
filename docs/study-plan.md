# CCAR-P Study Plan

Two paces: **6 weeks** (~6 h/week) or a **14-day intensive** (~2 h/day). The order follows the blueprint weights and the dependencies between domains: first the foundations everything else assumes (D2, D1), then the heaviest domain (D3), then quality and risk (D4, D5), and finally the operational domains (D7, D6).

## *Claude Architect* path courses (Anthropic Partner Academy) → domains

| Course (Skilljar) | Length | Domains | When |
|---|---|---|---|
| AI Capabilities and Limitations | short | D5, D2 | Week 1 |
| AI Fluency for Builders | short | D1.1, D7.3 | Week 1 |
| Claude Platform & Model Foundations | ~1 h | D2.1, D1.6 (entry point, features, model, context) | Week 1 |
| Claude Platform 101 | medium | D2, D3 (API, tools, caching) | Weeks 1–2 |
| Claude Code 101 | medium | D7 | Week 5 |
| Introduction to Model Context Protocol | medium | D3.6, D3.7, D5.2 | Week 3 |
| Introduction to subagents | short | D1.4, D7.2 | Week 2 |
| Product Foundations (Claude Code Delivery Readiness) | short | D2.1, D1.6 | Week 2 |
| Deployment Architecture | medium | **D1.6, D5.5** (4 routes, parity gaps, proxy, LLM gateway, residency) | Week 2 |
| Delivery Methodology | medium | **D6**, D1.5, D4.2 (ROI, pilots, baselines, adoption) | Week 6 |

Outside the path but very high-yield: **Building with the Claude API** (D3, D4 — tool use, RAG, evals), **Introduction to Agent Skills** (D2.5, D3.7, D7.1), **Claude Code in Action** (D7: hooks, commands, Agent SDK), **MCP Advanced Topics** (D3.6, D5.2), **Claude with Amazon Bedrock / Google Cloud** (D1.6 parity gaps). Plus the **Architect – Foundations** guide (its scope is assumed knowledge).

## 6-week plan

| Week | Focus | Repo | Skilljar | Practice |
|---|---|---|---|---|
| 1 | Baseline + D2 | [00](../modules/00_setup/), [02](../modules/02_models_prompting_context/) | Capabilities & Limitations, Platform & Model Foundations, Platform 101 | `mock -n 20` (baseline), `practice -d 2` |
| 2 | D1 | [01](../modules/01_solution_design/) | Subagents, Product Foundations, Deployment Architecture | `practice -d 1` |
| 3 | **D3** (21%) | [03](../modules/03_integration/) | MCP review, Building with the Claude API (tool use + RAG) | `practice -d 3 -n 15` ×2 |
| 4 | D4 + D5 | [04](../modules/04_evaluation_testing/), [05](../modules/05_governance_safety/) | Building with the Claude API (evals), Agent Skills | `practice -d 4`, `practice -d 5` |
| 5 | D7 + capstone (start) | [07](../modules/07_devprod_enablement/), [capstone](../modules/capstone/) | Claude Code 101, Claude Code in Action | daily `review` |
| 6 | D6 + mock exams | [06](../modules/06_stakeholder_lifecycle/) | Delivery Methodology | full `mock` ×2, review of weak objectives (`stats`) |

**Criteria for booking the exam:** two consecutive full mock exams at ≥ 80% weighted, no domain < 65%, and healthy calibration (you get ≥ 85% right of what you mark as "high confidence").

## 14-day intensive

| Day | Task |
|---|---|
| 1 | Setup + `mock -n 20` + mark the blueprint checklist |
| 2–3 | D3 (lesson + lab + `practice -d 3`) |
| 4 | D1 |
| 5 | D4 |
| 6 | D5 |
| 7 | D2 |
| 8 | Full mock exam #1 → `stats` → list of weak objectives |
| 9 | D7 + D6 |
| 10–11 | Reduced capstone (design + ADR + eval plan only, no implementation) |
| 12 | Targeted review of weak objectives + `review` |
| 13 | Full mock exam #2 |
| 14 | Only `review` and rereading the blueprint's "patterns to internalize." Nothing new. |

## Daily routine (40–45 min, any pace)
1. **Study Studio sprint (25 min):** your due flashcards + interleaved scenario questions across domains.
2. `python tools/quiz.py review` — what is due today under spaced repetition.
3. 1 checklist objective: explain it out loud in 2 minutes (Feynman technique). If you get stuck, go back to the lesson.
4. Write down in `progress/journal.md` one mistake and **the general rule** you take from it.

## Exam technique
- Read the **question** first (what is being asked: "the change that *most directly*…", "the constraint that *decides*…"), then read the scenario looking for explicit constraints.
- Mentally underline: residency/compliance, irreversibility, SLA, budget, who owns the runtime.
- Eliminate: options that rely on the model "behaving" for a real risk, "no trade-off" options, and those that fix a symptom (fewer retries) instead of the mechanism (idempotency).
- Pacing: 1.7 min/item. Flag and move on if you go past 3 min; 10 items are unscored and you don't know which ones.
