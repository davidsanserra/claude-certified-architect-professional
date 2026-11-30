# %% [markdown]
# # Lab 01 — Solution Design and Architecture
#
# **Goal:** practice the four design decisions that carry the most weight in D1:
#
# 1. **Exercise 1 (no API)** — *binding constraint finder*: encode a scenario's constraints and
#    filter surface × runtime combinations. (D1.6, D1.5)
# 2. **Exercise 2 (API, structured output)** — ask Claude for a human/Claude delegation matrix for a
#    business process and **critique it with deterministic rules** for reversibility/impact/accountability. (D1.1, D1.3)
# 3. **Exercise 3 (API)** — orchestrator → subagents: see how **synthesis** fails with a free-text handoff and
#    how a structured contract makes the failure detectable. (D1.4, D1.2)
#
# **Estimated cost:** a few cents (≈ 8-10 short calls to `claude-opus-5-5` with `effort="low"`; < USD 0.25).
# Exercise 1 does not use the API.
#
# **Blueprint objectives:** D1.1, D1.2, D1.3, D1.4, D1.5, D1.6.

# %%
import sys
from pathlib import Path

# Lets you run the lab from any subfolder of the repo (script or notebook).
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "tools" / "claude_helpers.py").exists())
sys.path.insert(0, str(ROOT))

# %% [markdown]
# ## Exercise 1 — Binding constraint finder (no API)
#
# Below is a **snapshot (Nov 2026)** of feature availability per surface, simplified from the
# availability table in the Claude docs. *⚠️ Verify in the docs before using it for real decisions.*
#
# Each candidate is a `surface × runtime` combination. Your task:
#
# 1. Complete `violations(candidate, scenario)` so that it returns the **list of reasons** why a candidate
#    breaks a **hard** constraint of the scenario (empty list = survivor).
# 2. Complete `ops_cost(candidate)` to rank survivors by how much the customer has to operate.
# 3. Run both scenarios and explain the trade-off accepted by the winning option.

# %%
SURFACES = {
    # operated_by: who operates the surface. features: the subset relevant to this lab.
    "claude_api":        {"operated_by": "anthropic", "cloud": None,
                          "features": {"managed_agents", "batches", "files_api", "skills_api", "code_execution",
                                       "inference_geo", "mcp_connector", "structured_outputs"}},
    "claude_platform_aws": {"operated_by": "anthropic", "cloud": "aws",
                          "features": {"managed_agents", "batches", "files_api", "skills_api", "code_execution",
                                       "inference_geo", "mcp_connector", "structured_outputs"}},
    "bedrock":           {"operated_by": "aws", "cloud": "aws",
                          "features": {"structured_outputs"}},
    "gcloud_anthropic":  {"operated_by": "anthropic", "cloud": "gcp",
                          "features": {"managed_agents", "batches", "files_api", "skills_api", "code_execution",
                                       "inference_geo", "structured_outputs"}},
    "vertex_ai":         {"operated_by": "google", "cloud": "gcp",
                          "features": {"structured_outputs"}},
    "foundry_hosted_on_azure": {"operated_by": "microsoft", "cloud": "azure",
                          "features": {"structured_outputs"}},
}

RUNTIMES = {
    # ops: how much the customer operates (0 = nothing, 3 = everything). Managed Agents needs the feature on the surface.
    "messages_loop":    {"ops": 3, "needs": set(),              "sandbox": "own"},
    "agent_sdk_selfhost": {"ops": 2, "needs": set(),            "sandbox": "own"},
    "managed_agents":   {"ops": 0, "needs": {"managed_agents"}, "sandbox": "anthropic_or_selfhosted"},
}

CANDIDATES = [(s, r) for s in SURFACES for r in RUNTIMES
              if RUNTIMES[r]["needs"] <= SURFACES[s]["features"]]  # combinations that exist

# Scenario A: insurer with current attestations on Bedrock; everything must stay on that surface.
SCENARIO_A = {
    "required_surface": "bedrock",       # hard constraint
    "required_features": set(),
    "platform_team": True,               # can operate its own runtime
}

# Scenario B: fintech with no platform team; needs a long-running agent with sandboxed code execution
# and US-only inference; already billed by Anthropic.
SCENARIO_B = {
    "required_surface": None,
    "required_features": {"inference_geo", "code_execution"},
    "platform_team": False,              # cannot operate its own runtime
}


# %%
def violations(candidate, scenario):
    """Returns the list of reasons (str) why the candidate breaks a hard constraint."""
    surface, runtime = candidate
    reasons = []
    # TODO: 1) required surface  2) required features present on the surface
    #       3) if there is no platform team, rule out runtimes with ops > 0... or with ops >= 2? Decide and justify.
    return reasons


def ops_cost(candidate):
    """Lower = better. TODO: use RUNTIMES[runtime]['ops'] (and, if you like, penalize surfaces with fewer features)."""
    return 0


def solve(scenario, name):
    alive, dead = [], []
    for c in CANDIDATES:
        m = violations(c, scenario)
        (dead if m else alive).append((c, m))
    alive.sort(key=lambda x: ops_cost(x[0]))
    print(f"\n== {name} ==")
    for c, _ in alive:
        print(f"  OK   {c[0]:<26} × {c[1]:<20} ops={ops_cost(c)}")
    for c, m in dead:
        print(f"  OUT  {c[0]:<26} × {c[1]:<20} ← {'; '.join(m)}")


solve(SCENARIO_A, "Scenario A")
solve(SCENARIO_B, "Scenario B")

# %%
# --- SOLUTION ---
def violations(candidate, scenario):
    surface, runtime = candidate
    reasons = []
    if scenario["required_surface"] and surface != scenario["required_surface"]:
        reasons.append(f"surface must be {scenario['required_surface']}")
    missing = scenario["required_features"] - SURFACES[surface]["features"]
    # code_execution in your own runtime can be replaced by your own sandbox... but only if someone can operate it.
    if runtime != "managed_agents" and scenario["platform_team"]:
        missing -= {"code_execution"}
    if missing:
        reasons.append(f"missing features: {sorted(missing)}")
    if not scenario["platform_team"] and RUNTIMES[runtime]["ops"] >= 2:
        reasons.append("requires operating your own runtime/sandbox and there is no team to do it")
    return reasons


def ops_cost(candidate):
    surface, runtime = candidate
    return RUNTIMES[runtime]["ops"]


solve(SCENARIO_A, "Scenario A (solution)")
solve(SCENARIO_B, "Scenario B (solution)")
# Expected reading:
#  A → survivors: bedrock × agent_sdk_selfhost (wins: less ops than your own loop) and bedrock × messages_loop.
#      Accepted trade-off: operating the runtime and the sandbox + feature lag vs. the Claude API.
#  B → survivors: the Anthropic-operated surfaces × managed_agents (claude_api, claude_platform_aws,
#      gcloud_anthropic), with inference_geo="us" set on the agent's model.
#      Accepted trade-off: beta, tool data through Anthropic's control plane, dependency on its runtime.

# %% [markdown]
# **Reflection question:** in scenario A, what would have to change in the constraints for
# `claude_platform_aws × managed_agents` to be acceptable? (Hint: the constraint is not "AWS", it is "Bedrock with its
# attestations". Platform on AWS is operated by Anthropic, not by AWS.)

# %% [markdown]
# ## API setup (exercises 2 and 3)

# %%
from typing import List, Literal

from pydantic import BaseModel

from tools.claude_helpers import MODELS, ask, client, show_usage

MODEL = MODELS["opus"]

# %% [markdown]
# ## Exercise 2 — Delegation matrix as structured output + deterministic critique
#
# Claude proposes a delegation matrix for the process below using `client.messages.parse` with a Pydantic
# model. Then **you** encode the D1.1 rules and check the proposal. The point of the exercise is to
# see that **the delegation policy lives in code**, not in the model's judgment.

# %%
PROCESS = """
Accounts payable process at a distributor (1,200 invoices/month):
1. Receive the PDF invoice by email and extract vendor, amount, date, and PO number.
2. Match it against the purchase order and the delivery note (three-way match).
3. Classify discrepancies (price, quantity, nonexistent PO).
4. Email the vendor requesting a credit note when there is a price discrepancy.
5. Approve payment of invoices that match (amounts from €50 to €180,000).
6. Issue the bank transfer.
7. Post the journal entry (can be reversed with a reversing entry).
8. Sign off the monthly close of the vendor account (required by the auditor; signed by the controller).
"""


class Step(BaseModel):
    number: int
    step: str
    actor: Literal["claude", "human", "collaborative"]
    reversible: bool
    impact: Literal["low", "medium", "high"]
    named_accountability: bool  # a specific person must answer legally/contractually
    control: str                # gate, rule-based validation, sampling...
    justification: str


class DelegationMatrix(BaseModel):
    steps: List[Step]


response = client.messages.parse(
    model=MODEL,
    max_tokens=8000,
    output_config={"effort": "low"},
    system="You are a solutions architect. You answer in English, concisely.",
    messages=[{
        "role": "user",
        "content": "Propose a Claude/human/collaborative delegation matrix for this process, one item per "
                   "numbered step, assessing reversibility, impact, and accountability:\n" + PROCESS,
    }],
    output_format=DelegationMatrix,
)
show_usage(response, "matrix")
matrix = response.parsed_output
for p in matrix.steps:
    print(f"{p.number}. [{p.actor:<13}] rev={p.reversible!s:<5} imp={p.impact:<6} acc={p.named_accountability!s:<5} {p.step}")

# %% [markdown]
# ### Your turn
# Complete `critique(matrix)` with these rules (D1.1) and return a list of findings `(number, rule, detail)`:
#
# - **R1** — **Irreversible + high-impact** step → the actor cannot be `"claude"`.
# - **R2** — `named_accountability=True` → the actor must be `"human"` or `"collaborative"`.
# - **R3** — **Reversible + low-impact** step assigned to `"human"` → possible **over-gating** (warning, not an error).
# - **R4** — Irreversible step with actor `"collaborative"` whose `control` does not mention approval/a gate → warning.
#
# Also, **do not trust the model's classification**: override `reversible`/`impact` for the steps you
# know (e.g., the transfer in step 6 is irreversible and high-impact no matter what).

# %%
KNOWN_FACTS = {
    # number: (reversible, impact) — business truth, not the model's opinion
    # TODO: fill in at least steps 4, 6, and 7
}


def critique(matrix):
    findings = []
    # TODO: apply KNOWN_FACTS and rules R1-R4
    return findings


for h in critique(matrix):
    print(h)

# %%
# --- SOLUTION ---
KNOWN_FACTS = {
    4: (False, "medium"),  # an email sent to a third party cannot be "unsent"
    5: (True, "high"),     # approving is reversible until the payment is issued, but high-impact
    6: (False, "high"),    # transfer: irreversible in practice
    7: (True, "medium"),   # reversing entry
    8: (False, "high"),    # sign-off before the auditor
}
APPROVAL_KEYWORDS = ("approv", "gate", "validat", "review", "sign", "confirm")


def critique(matrix):
    findings = []
    for p in matrix.steps:
        rev, imp = KNOWN_FACTS.get(p.number, (p.reversible, p.impact))
        if (rev, imp) != (p.reversible, p.impact):
            findings.append((p.number, "RECLASSIFIED", f"model said rev={p.reversible}/imp={p.impact}; actual rev={rev}/imp={imp}"))
        if not rev and imp == "high" and p.actor == "claude":
            findings.append((p.number, "R1-ERROR", "irreversible + high impact delegated 100% to Claude"))
        if p.named_accountability and p.actor == "claude":
            findings.append((p.number, "R2-ERROR", "named accountability with no human"))
        if rev and imp == "low" and p.actor == "human":
            findings.append((p.number, "R3-WARNING", "possible over-gating of a reversible, low-impact step"))
        if not rev and p.actor == "collaborative" and not any(k in p.control.lower() for k in APPROVAL_KEYWORDS):
            findings.append((p.number, "R4-WARNING", f"irreversible with no explicit gate in control: {p.control!r}"))
    return findings


for h in critique(matrix):
    print(h)
# Expected: the model usually gets steps 6 and 8 right, but often marks step 4 (email to the vendor) as
# reversible or leaves it 100% to Claude. The critique in code always catches it; a "please be careful" does not.
# Alternative design that makes step 4 reversible: Claude saves the email to drafts and a human
# (or a rule based on the discrepancy amount) sends it.

# %% [markdown]
# ## Exercise 3 — Orchestrator → subagents: where synthesis fails
#
# The orchestrator hands out 3 vendor fact sheets (one per subagent) and then synthesizes the answer to:
# *"Which vendors meet: EU data residency, ISO 27001 certification, and SLA ≥ 99.9%?"*
#
# **Nubia**'s fact sheet **says nothing** about residency. The correct status is "unknown", not "meets".
#
# - **Version A:** subagents return free text; the orchestrator synthesizes in free text.
# - **Version B:** subagents return a **structured contract** with `status`, evidence, and `missing_info`;
#   the synthesis is **deterministic** in Python.

# %%
VENDOR_SHEETS = {
    "Atria": "Atria Cloud. Data centers in Frankfurt and Paris; EU customer data does not leave the EU. "
             "ISO 27001 certified since 2021. Contractual availability SLA of 99.95%.",
    "Borealis": "Borealis Systems. Processing in the US with a replica in Ireland. ISO 27001 audit "
                "in progress (expected Q3). SLA 99.9%.",
    "Nubia": "Nubia Data. Company headquartered in Madrid with customers across Europe. ISO 27001 current. "
             "Target availability of 99.99% with service credits.",
}
CRITERIA = ["EU data residency", "current ISO 27001 certification", "SLA >= 99.9%"]

# --- Version A: free text ---
summaries = {}
for name, sheet in VENDOR_SHEETS.items():
    summaries[name] = ask(
        f"Assess the vendor against these criteria: {CRITERIA}. Answer in 2-3 sentences.\n\nFact sheet: {sheet}",
        model=MODEL, effort="low", max_tokens=4000,
    )
free_synthesis = ask(
    "You are the orchestrator. Using these summaries from your subagents, state which vendors meet ALL the criteria. "
    "Be brief.\n\n" + "\n\n".join(f"## {k}\n{v}" for k, v in summaries.items()),
    model=MODEL, effort="low", max_tokens=4000,
)
print(free_synthesis)

# %% [markdown]
# **Observe:** does the free-text synthesis explicitly say that Nubia's residency is *unknown*? Can you reliably
# extract, with code, which criterion failed and on what evidence? Even if it gets it right this time, **you have no
# contract** that guarantees you will catch it next time (different wording, a different model, 30 vendors).
#
# ### Your turn — Version B
# Define the `SubagentResult` contract (hint: a per-criterion `status` with values `meets`/`does_not_meet`/`unknown`
# and a textual `evidence` quoted from the fact sheet) and write `synthesize()` in Python so that an `unknown` never
# turns into `meets`.

# %%
# TODO: define the Pydantic classes and the synthesize(results) -> dict function
class CriterionAssessment(BaseModel):
    criterion: str
    status: str      # TODO: restrict with Literal
    evidence: str


class SubagentResult(BaseModel):
    vendor: str
    assessments: List[CriterionAssessment]


def synthesize(results):
    # TODO
    return {}

# %%
# --- SOLUTION ---
class CriterionAssessment(BaseModel):
    criterion: str
    status: Literal["meets", "does_not_meet", "unknown"]
    evidence: str  # verbatim quote from the fact sheet, or "" if there is none


class SubagentResult(BaseModel):
    vendor: str
    assessments: List[CriterionAssessment]
    missing_info: List[str]


BRIEF = (
    "You are an evaluator subagent. Assess ONLY from the given fact sheet; do not infer. For each criterion use "
    "'unknown' if the fact sheet does not state it explicitly, and copy into 'evidence' the verbatim sentence that "
    "supports it (or an empty string). List in missing_info what would need to be asked of the vendor."
)

results = []
for name, sheet in VENDOR_SHEETS.items():
    r = client.messages.parse(
        model=MODEL, max_tokens=4000, output_config={"effort": "low"}, system=BRIEF,
        messages=[{"role": "user", "content": f"Vendor: {name}\nCriteria: {CRITERIA}\nFact sheet: {sheet}"}],
        output_format=SubagentResult,
    )
    show_usage(r, f"subagent {name}")
    results.append(r.parsed_output)


def synthesize(results):
    table = {}
    for res in results:
        statuses = {e.criterion: e.status for e in res.assessments}
        if len(statuses) != len(CRITERIA):  # task boundary: the subagent did not cover everything
            verdict = "incomplete"
        elif all(s == "meets" for s in statuses.values()):
            verdict = "meets"
        elif any(s == "does_not_meet" for s in statuses.values()):
            verdict = "does_not_meet"
        else:
            verdict = "pending_verification"  # there is an 'unknown' and no 'does_not_meet'
        table[res.vendor] = {"verdict": verdict, "statuses": statuses, "missing": res.missing_info}
    return table


for vendor, info in synthesize(results).items():
    print(f"{vendor:<9} → {info['verdict']:<22} {info['statuses']}  missing={info['missing']}")
# Expected: Atria → meets; Borealis → does_not_meet (ISO in progress, residency not EU-only);
# Nubia → pending_verification (residency unknown: headquartered in Madrid ≠ data in the EU).
# D1.4 lesson: the fix is not "ask the orchestrator to be careful"; it is changing the handoff CONTRACT
# and taking the synthesis rule out of the model when it is deterministic.

# %% [markdown]
# ## Wrap-up
# - Which part of this lab corresponds to the delegation boundary (D1.1/D1.3) and which to decomposition (D1.4)?
# - If the orchestrator were going to **execute** an action (sign a contract with the vendor), where would you put the gate?
# - What would you instrument (D1.2) to know, in production, how many `unknown` statuses are being resolved by hand?
