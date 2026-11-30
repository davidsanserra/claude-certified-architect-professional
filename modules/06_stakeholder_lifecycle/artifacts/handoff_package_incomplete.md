# Handoff package — Policy assistant (Meridiano Insurance)
> Fictional document for study purposes. It contains **intentional** gaps: do not use it as a template.

**From:** the integrator's project team · **To:** Meridiano's IT Operations team
**Handoff date:** Nov 20, 2026 · **Planned go-live:** Dec 1, 2026

## 1. System summary
Workflow in ECS containers (Meridiano's AWS account) that calls Claude on Amazon Bedrock:
1. Query **classifier** (coverage / claim / other).
2. **Extractor** of 14 fields from PDF policies with JSON output (schema v1.2).
3. **Writer** of answers to brokers; denials go through the underwriters' queue.

## 2. Models

| Component | Model |
|---|---|
| Classifier | Claude Sonnet 4.5 (worked well in the August pilot) |
| Extractor and writer | "The latest available Opus": the `deploy.sh` script queries the model list at deploy time and uses the most recent one |

## 3. Evaluation
- There is an eval set of 250 policies in `s3://meridiano-ia/evals/`. It runs with `make eval` and produces an HTML report.

## 4. Prompts
- The prompts are in the source code (`app/prompts.py`), as Python constants.

## 5. Credentials
- Bedrock access uses the ECS task's IAM role.
- The API key for the third-party OCR service is in the `.env` file on the `dev-jlopez-01` server; it is copied by hand on every deployment.

## 6. Monitoring
- CloudWatch dashboard with: number of requests, average latency, HTTP errors.

## 7. Contacts
- Questions: post in the `#proyecto-polizas` channel (the integrator's team leaves the project on Dec 5, 2026).

## 8. Open items
- Nothing relevant.
