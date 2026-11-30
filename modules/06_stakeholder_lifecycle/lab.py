# %% [markdown]
# # Lab 06 — Stakeholder Communication and Lifecycle Management
#
# **Goal:** review three artifacts from a realistic (fictional) project (Meridiano Insurance) the way the exam asks:
#
# 1. **Exercise 1** — draft SLA: classify each commitment as supportable or not, and why. (D6.1)
# 2. **Exercise 2** — ADR-007: find the ignored constraint and the overpromising language. (D6.2)
# 3. **Exercise 3** — handoff package: find what would block the receiving team. (D6.3)
# 4. **Exercise 4 (optional, API)** — use Claude as a reviewer with structured output and **compare its findings with
#    the answer key** (precision / recall / false positives).
# 5. **Exercise 5** — rewrite commitments and the residual risk section.
#
# **Estimated cost:** exercises 1-3 and 5 use no API. Exercise 4: 3 calls to `claude-opus-5-5` with `effort="medium"`
# (a few cents, < USD 0.20).
#
# **Blueprint objectives:** D6.1, D6.2, D6.3 (plus discovery/lifecycle from the November guide).

# %%
import sys
from pathlib import Path

ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "tools" / "claude_helpers.py").exists())
sys.path.insert(0, str(ROOT))
ART = ROOT / "modules" / "06_stakeholder_lifecycle" / "artifacts"

SLA = (ART / "discovery_notes_sla_draft.md").read_text(encoding="utf-8")
ADR = (ART / "adr_007_runtime_flawed.md").read_text(encoding="utf-8")
HANDOFF = (ART / "handoff_package_incomplete.md").read_text(encoding="utf-8")
print(SLA)

# %% [markdown]
# ## Finding code catalog
# We use a closed set of codes so we can **score** your answers and Claude's against the same key.

# %%
CATALOG = {
    # --- D6.1: commitments (SLA) ---
    "ok_supportable": "The commitment is supportable as written.",
    "determinism": "Promises identical / deterministic outputs from the model.",
    "absolute_accuracy": "Promises 100% accuracy or zero errors.",
    "uncontrolled_latency": "Promises latency on a surface/quota/input that is not controlled, or with no conditions.",
    "behavioral_guarantee": "Guarantees the model will never do something (relying only on instructions).",
    "model_freeze": "Promises the same unchanged model beyond its lifecycle.",
    "fixed_cost": "Promises a fixed cost regardless of volume, with no limits or behavior when exceeded.",
    "absolute_availability": "Promises 100% availability while depending on a third party.",
    # --- D6.2: ADR ---
    "ignored_constraint": "The decision violates or ignores a documented binding constraint.",
    "model_overpromise": "States model behavior as a guaranteed fact.",
    "no_alternatives": "Does not document the options considered and why they were rejected.",
    "no_residual_risk": "Does not document residual risk, mitigation, or owner.",
    "no_review_triggers": "Does not say when to revisit the decision (deprecation, eval, beta, cost).",
    "beta_status_omitted": "Depends on a beta feature without saying so or assessing the risk.",
    # --- D6.3: handoff ---
    "model_not_pinned": "No exact model ID pinned per component.",
    "deprecation_undocumented": "Does not document deprecation/retirement dates or a migration plan.",
    "evals_without_thresholds": "There are evals but no acceptance thresholds or rule for when they are mandatory.",
    "prompts_unversioned": "Prompts/configuration without versioning or a change process.",
    "rate_limits_missing": "Does not document quotas/rate limits or expected peaks.",
    "insecure_secrets": "Secrets outside a secrets manager / no rotation.",
    "alerts_missing": "Dashboards without alerts that have a threshold and a recipient (or missing key metrics).",
    "escalation_missing": "No on-call, severities, or provider contact.",
    "fallback_missing": "No defined behavior for errors, exhausted quota, or provider outage.",
    "budget_missing": "No cost budget, alerts, or limit.",
}


def score(mine, key, name):
    """mine/key: dict id -> code (exercise 1) or set of codes (exercises 2-3)."""
    if isinstance(key, dict):
        correct = sum(mine.get(k) == v for k, v in key.items())
        print(f"{name}: {correct}/{len(key)} correct")
        for k, v in key.items():
            if mine.get(k) != v:
                print(f"   {k}: you={mine.get(k)!r}  key={v!r}")
    else:
        mine, key = set(mine), set(key)
        tp = mine & key
        print(f"{name}: recall={len(tp)}/{len(key)}  false positives={sorted(mine - key)}")
        print(f"   you missed: {sorted(key - mine)}")

# %% [markdown]
# ## Exercise 1 — Draft SLA (D6.1)
# For each commitment S1…S9 in the artifact, assign **one** code from the catalog (use `ok_supportable` if it is supportable).
# Before looking at the solution, also think about which **discovery note** (N1…N8) contradicts each one or leaves it unsupported.

# %%
MY_SLA = {
    "S1": "",  # TODO
    "S2": "",
    "S3": "",
    "S4": "",
    "S5": "",
    "S6": "",
    "S7": "",
    "S8": "",
    "S9": "",
}

# %%
# --- SOLUTION ---
KEY_SLA = {
    "S1": "determinism",             # the audit need (N5) is met by logging inputs, version, and evidence, not with identical outputs
    "S2": "absolute_accuracy",       # also N7: there is no baseline for the human error rate
    "S3": "uncontrolled_latency",    # p99 on a shared surface, with 120-page PDFs; N4 "instant" is not a measurable requirement
    "S4": "behavioral_guarantee",    # can only be reduced with layered controls and measured on a red-team set
    "S5": "model_freeze",            # models get deprecated; 4 years > typical lifecycle
    "S6": "fixed_cost",              # N6: the sponsor wants predictability → budget with alerts and a limit
    "S7": "ok_supportable",          # structured outputs guarantees format (not truthfulness)
    "S8": "ok_supportable",          # gate in code before displaying → supportable
    "S9": "absolute_availability",
}
score(MY_SLA, KEY_SLA, "SLA")

# %% [markdown]
# **Discovery gaps** you should have flagged even though they are not in the scoring table:
# N1 ("a lot of" queries) and N4 ("instant") are not measurable; N7 leaves the extraction success criterion without a
# baseline; nobody owns the denied-coverage decision (accountability) beyond "an underwriter".

# %% [markdown]
# ## Exercise 2 — ADR-007 (D6.2)
# List the codes that apply. Hint: read notes **N3** and **N8** in the discovery artifact before the ADR.

# %%
print(ADR)
MY_ADR = set()  # TODO: e.g., {"ignored_constraint", ...}

# %%
# --- SOLUTION ---
KEY_ADR = {
    "ignored_constraint",        # N3: custody in the AWS account + audited Bedrock; Managed Agents is not on Bedrock
    "model_overpromise",         # "Claude makes no extraction errors with structured outputs"; "99% guaranteed"
    "no_alternatives",           # no comparison with a self-hosted Agent SDK on ECS (N8) or a custom workflow on Bedrock
    "no_residual_risk",
    "no_review_triggers",
    "beta_status_omitted",       # Managed Agents is in beta
}
score(MY_ADR, KEY_ADR, "ADR")

# %% [markdown]
# ## Exercise 3 — Handoff package (D6.3)
# List the codes that apply. Think about **what the Operations team would do on Dec 2 at 3 a.m.** with this
# document and the integrator already off the project.

# %%
print(HANDOFF)
MY_HANDOFF = set()  # TODO

# %%
# --- SOLUTION ---
KEY_HANDOFF = {
    "model_not_pinned",            # "the latest available Opus" is resolved on every deployment; classifier without an exact ID
    "deprecation_undocumented",    # Claude Sonnet 4.5 is deprecated (on the Claude API it retires on Nov 30, 2026;
                                   # Bedrock sets its own schedule — the handoff does not document it)
    "evals_without_thresholds",    # there is an eval set and a command, but no threshold and no rule for when it is a release gate
    "prompts_unversioned",         # constants in the code with no versioning/change process
    "rate_limits_missing",         # nothing about Bedrock quotas or peaks
    "insecure_secrets",            # OCR API key in a .env file on a personal server, copied by hand
    "alerts_missing",              # dashboard without alerts; average latency (not p95), no escalation rate or cost
    "escalation_missing",          # only a Slack channel for a team that leaves on Dec 5
    "fallback_missing",
    "budget_missing",
}
score(MY_HANDOFF, KEY_HANDOFF, "Handoff")
# The most blocking: the classifier's deprecated model + "latest model" at deploy time. A routine redeploy
# changes the extractor's model without passing the eval, and the classifier may stop responding on the retirement date.

# %% [markdown]
# ## Exercise 4 (optional, API) — Claude as a reviewer, compared with the key
#
# We ask Claude for the findings with **structured output** restricted to the catalog (`Literal`) and score them
# with the same function. Pay special attention to:
# - **False positives** on S7/S8 (supportable commitments that a "strict" reviewer flags anyway).
# - Whether it detects the ADR's **ignored constraint**, which requires cross-referencing two documents.
#
# Lesson: an LLM reviewer is useful as a **second read**, but its output is **evaluated against a key**, like
# any other component (D4). It does not replace review by the accountable architect.

# %%
from typing import List, Literal

from pydantic import BaseModel

from tools.claude_helpers import MODELS, client, show_usage

Code = Literal[tuple(CATALOG.keys())]  # closed enum in the schema


class Finding(BaseModel):
    reference: str  # e.g., "S3", "Decision", "Section 2"
    code: Code
    explanation: str


class Review(BaseModel):
    findings: List[Finding]


REVIEWER_SYSTEM = (
    "You are an architect who reviews LLM systems. You review project artifacts and return findings using "
    "ONLY the codes in the catalog. Do not flag something as a problem if it is supportable. "
    "Catalog:\n" + "\n".join(f"- {k}: {v}" for k, v in CATALOG.items())
)


def review(task, *documents):
    r = client.messages.parse(
        model=MODELS["opus"],
        max_tokens=8000,
        output_config={"effort": "medium"},
        system=REVIEWER_SYSTEM,
        messages=[{"role": "user", "content": task + "\n\n" + "\n\n---\n\n".join(documents)}],
        output_format=Review,
    )
    show_usage(r, "reviewer")
    return r.parsed_output.findings


f_sla = review("Classify EACH commitment S1..S9 in the SLA with exactly one code (reference = 'S1'...).", SLA)
claude_sla = {f.reference.strip(): f.code for f in f_sla}
score(claude_sla, KEY_SLA, "Claude · SLA")

f_adr = review("Review the ADR. Use the discovery notes as the context for constraints.", SLA, ADR)
score({f.code for f in f_adr}, KEY_ADR, "Claude · ADR")

f_hand = review("Review the handoff package: what would block the receiving team? Today's date: Nov 30, 2026.",
                HANDOFF)
score({f.code for f in f_hand}, KEY_HANDOFF, "Claude · Handoff")

# %% [markdown]
# **Questions:** do Claude's false positives match yours? What would you change in the reviewer prompt
# or in the catalog to reduce them *without* losing recall? How many runs would you need to know whether an improvement
# is real and not variance (D4.4)?

# %% [markdown]
# ## Exercise 5 — Rewrite (no API)
# Rewrite S1, S3, and S6 as supportable commitments and write the **Residual risk** section of the corrected ADR-007.

# %%
REWRITE = {
    "S1": "TODO",
    "S3": "TODO",
    "S6": "TODO",
    "ADR_residual_risk": "TODO",
}

# %%
# --- SOLUTION (one of several valid ones) ---
REWRITE = {
    "S1": "Every answer is logged with: the query, the prompt and model versions, the policy excerpts used, and the "
          "decision. Format guaranteed by schema. On the consistency eval set (n=100, 5 runs/case), the coverage "
          "decision matches in ≥ 97% of cases.",
    "S3": "Text queries: p95 < 4 s to first visible token, measured at the portal, for queries without an "
          "attachment. Policy extraction: asynchronous, p95 < 10 min for PDFs ≤ 120 pages. If the provider degrades, "
          "the portal shows 'answer in progress' and the query is queued.",
    "S6": "Monthly budget of €5,000 with alerts at 70% and 90%. At 100%: extraction switches to deferred mode and "
          "queries continue to be served up to a hard limit of €6,000, agreed with the sponsor.",
    "ADR_residual_risk": "| Feature lag on Bedrock vs. the Claude API | medium/low | Quarterly review; "
          "missing features are covered in the self-hosted runtime | Architect | Release notes |\n"
          "| Extraction errors not caught by schema validation | medium/high | Cross-field "
          "validations + 5% human sampling + eval before every change | Operations lead | Correction rate in the core system |\n"
          "| Operating the self-hosted runtime (patching, scaling) | medium/medium | Runbook + platform team on-call "
          "(N8) | Platform | ECS alerts |",
}
for k, v in REWRITE.items():
    print(f"## {k}\n{v}\n")
