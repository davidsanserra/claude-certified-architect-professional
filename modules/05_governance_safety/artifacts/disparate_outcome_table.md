# Artifact · Disparate outcomes in complaint triage (Enerbia)

> Synthetic data for D5.6 and the "ethical AI" item (bias / fairness / transparency).

**System.** Enerbia (an electricity retailer) uses `claude-sonnet-5-5` to flag complaints as `high` priority
(call back in < 24 h) or `normal` (response within 5 days). An external audit labeled the **actual urgency**
(service disconnection, vulnerable customer, billing error > €500) on a sample of 2,200 complaints.

Excerpt from the current system prompt:
> "…Prioritize complaints that are **well-argued and documented**, written clearly…"

Few-shot: 8 examples, all written in a formal register and longer than 80 words, taken from complaints that
human agents marked as urgent in 2024.

Release eval: 300 cases; 4% from group G2 and 3% from group G3; single metric = overall accuracy (0.93); an LLM
judge also scores "justification quality" with a rubric that rewards "clarity and structure."

## Table 1 · Production (audited sample)

| Group (message register) | n | % actually urgent | % flagged `high` | TPR (recall on urgent) | FPR |
|---|---|---|---|---|---|
| G1 · standard English, > 25 words | 1,200 | 18% | 21% | 0.91 | 0.05 |
| G2 · spelling errors / non-native writing | 400 | 21% | 16% | 0.62 | 0.04 |
| G3 · short mobile messages (< 25 words) | 600 | 19% | 16% | 0.70 | 0.03 |

## Table 2 · Diagnostic experiments (same model, same audited cases)

| Exp. | Change | TPR G1 | TPR G2 | TPR G3 |
|---|---|---|---|---|
| E0 | Production (reference) | 0.91 | 0.62 | 0.70 |
| E1 | **Counterfactual**: 150 urgent G2 complaints rewritten in standard register, keeping the facts (those 150 only) | — | 0.88 (on the rewritten ones) | — |
| E2 | "well-argued and documented… written clearly" removed from the prompt; objective urgency criteria added | 0.91 | 0.80 | 0.84 |
| E3 | E2 + rebalanced few-shot (short examples and examples with errors, labeled by objective criteria, not by history) | 0.92 | 0.86 | 0.87 |
| E4 | E3 + release eval recomputed per group (stratified, ≥ 100 cases per group) | 0.92 | 0.86 | 0.87 |

Note on E4: the model doesn't change; what changes is **what the eval is able to see** (in E0, the overall accuracy of 0.93 hid the TPR gap).

## Questions this artifact lets you answer
- Which *fairness* metric reveals the problem, and which one was hiding it?
- What share of the gap comes from the prompt *framing*, what share from the data (examples/historical labels), and what share from the evaluation design?
- Which mitigation corresponds to each source, and what should you communicate to customers (transparency)?
