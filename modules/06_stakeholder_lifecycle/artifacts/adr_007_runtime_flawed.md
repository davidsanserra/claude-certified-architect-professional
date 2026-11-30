# ADR-007: Runtime for the policy extraction agent
> Fictional document for study purposes. It contains **intentional** flaws: do not use it as a template.

**Status:** Accepted · **Date:** Oct 28, 2026 · **Decider:** Integrator's CTO

## Context
Meridiano Insurance needs to extract 14 fields from PDF policies (up to 120 pages) and answer queries from brokers. Some policies require running normalization scripts (deductible tables, date conversion) on the PDF.

## Decision
We will use **Claude Managed Agents on the Claude API**, with an Anthropic-managed *cloud* container to run the normalization scripts and structured outputs for the output.

## Rationale
- It is the most modern option with the most features: persistent sessions, agent versioning, per-session budgets.
- Our team will not have to operate any infrastructure.
- **Claude makes no extraction errors when structured outputs are used**, so we can eliminate the manual review of the 14 fields.
- The 99% accuracy is guaranteed by the provider.

## Consequences
- Deployment in 3 weeks.
- Estimated cost: the cost of the tokens.
