# Meridiano Insurance — Discovery notes and draft SLA
> Fictional document for study purposes. It contains **intentional** flaws: do not use it as a template.

**Project:** Policy assistant (answers to brokers about coverage + data extraction from PDF policies)
**Date:** Oct 14, 2026 · **Written by:** the integrator's presales team
**Attendees:** Director of Operations (sponsor), Head of IT Risk, 2 brokers, the integrator's CTO

## 1. Discovery notes

- N1. Brokers ask "a lot of" coverage questions every day; today a team of 6 people answers them with an average turnaround of "a few hours".
- N2. They also want to extract 14 fields from each PDF policy (policyholder, sum insured, deductible, exclusions…) to load them into the core insurance system.
- N3. **Data custody (IT Risk):** all customer data resides in Meridiano's AWS account (eu-west-1). In 2025, after an audit, the risk committee approved the use of **Amazon Bedrock** within that account; any other processing provider requires a new 6-9 month audit.
- N4. Brokers want an "instant" answer in the portal.
- N5. Operations wants to be able to "audit why the assistant answered something".
- N6. Approved annual budget: €60,000. The sponsor wants "a fixed fee so there are no surprises".
- N7. The human team's current extraction error rate has not been measured.
- N8. Meridiano's platform team (4 people) has been operating containers on ECS for 3 years.

## 2. Draft SLA (contract annex)

| # | Commitment |
|---|---|
| S1 | For the same query, the assistant will **always return the same answer, word for word**, to make auditing easier. |
| S2 | Extraction of the 14 fields will have **100% accuracy**. |
| S3 | **p99 end-to-end latency < 800 ms** for any query, including policies of up to 120 pages. |
| S4 | The assistant will **never** give an answer that could be interpreted as legal advice. |
| S5 | **The same model, unchanged, will be used for the 4-year** term of the contract. |
| S6 | The cost will be a **fixed fee of €5,000/month**, regardless of the volume of queries and policies. |
| S7 | Every extraction output will be **valid JSON conforming to the agreed schema** (version 1.2). |
| S8 | Every answer that **denies** coverage will be reviewed by a Meridiano underwriter **before** it is shown to the broker. |
| S9 | **100%** service availability. |

## 3. Next steps
- Sign the SLA next week and start the design.
