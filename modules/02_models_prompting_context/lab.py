# %% [markdown]
# # Lab 02 — Caching, Prompt Diagnosis, Effort, and Context Budgeting
#
# **Blueprint objectives:** D2.1 (tier), D2.2 (system prompt diagnosis), D2.3 (technique: structured
# output), D2.4 (token economics), D2.5 (breakpoints and invalidators), D2.6 (effort).
#
# **Estimated cost:** < $0.30 total (order of magnitude: a few cents per exercise).
# - (a) caching: 4 calls to Haiku 5.5 with a ~3K-token system prompt → < $0.01
# - (b) classifier: 12 calls to Opus 5.5 at effort `low` → ~$0.05
# - (c) effort: 4 calls to Opus 5.5 (`low` vs `high`) → ~$0.05-0.20 (depends on how much it thinks)
# - (d) `count_tokens`: no inference charge (subject to rate limits; ⚠️ Verify in the docs)
#
# Exercises: each one has a prompt → a `# TODO` cell → a `# --- SOLUTION ---` cell.
# Run the cells in order. If you don't want to spend anything, read the solutions and the expected-output comments.

# %%
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# Locate the repo root (works both as a script and as a notebook) so we can import tools/
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "tools" / "claude_helpers.py").exists())
sys.path.insert(0, str(ROOT))

from tools.claude_helpers import (  # noqa: E402
    MODELS, PRICES, CACHE_WRITE_MULTIPLIER, client, estimate_cost, require_key, show_usage, text_of,
)

require_key()

# %% [markdown]
# ## (a) Measuring prompt caching — D2.4 / D2.5
#
# We will send **the same long system prompt twice** with `cache_control` on the system block.
# - 1st call: you should see `cache_creation_input_tokens > 0` (write, ~1.25× input).
# - 2nd call: you should see `cache_read_input_tokens > 0` (read, ~0.1× input; 0.05× on Opus/Sonnet 5.5).
#
# We use **Haiku 5.5** because this exercise is about cost and the task is trivial (we are measuring the
# cache, not quality). The minimum cacheable prefix on 5.x models is 512 tokens; our system prompt is ~3K.

# %%
def build_policy_manual() -> str:
    """Deterministic manual (~3K tokens). Deterministic = the same bytes on every call."""
    sections = []
    for i in range(1, 31):
        sections.append(
            f"## Policy {i:02d}\n"
            f"Rule {i}.1: Refunds in category {i} are approved if the request arrives within "
            f"{10 + i} calendar days of purchase and the customer provides the order number.\n"
            f"Rule {i}.2: If the amount exceeds {100 * i} EUR, review by a human supervisor is required.\n"
            f"Rule {i}.3: Never share other customers' data; refer the request to privacy@example.com."
        )
    return "You are ACME's refund policy assistant. Answer only according to this manual.\n\n" + \
        "\n\n".join(sections)


POLICY_MANUAL = build_policy_manual()
CACHE_MODEL = MODELS["haiku"]


def call_with_system(system_text: str, question: str):
    return client.messages.create(
        model=CACHE_MODEL,
        max_tokens=1024,
        output_config={"effort": "low"},
        system=[{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": question}],
    )

# %% [markdown]
# ### Exercise a.1
# Call `call_with_system(POLICY_MANUAL, ...)` twice with different questions and display the `usage`
# of each response with `show_usage`. Note `cache_creation_input_tokens` and `cache_read_input_tokens`.

# %%
# TODO: two calls with the same system prompt and different questions; print show_usage(r1), show_usage(r2)
# r1 = ...
# r2 = ...

# %%
# --- SOLUTION ---
r1 = call_with_system(POLICY_MANUAL, "What is the refund window for category 3?")
show_usage(r1, "call 1 (writes cache)")
r2 = call_with_system(POLICY_MANUAL, "What amount requires a supervisor in category 7?")
show_usage(r2, "call 2 (reads cache)")
# Expected: call 1 → cache_write ≈ size of the system prompt, cache_read=0
#           call 2 → cache_write=0, cache_read ≈ size of the system prompt, input_tokens = the question only

# %% [markdown]
# ### Exercise a.2 — Savings at N calls/day
# Using the measured tokens, compute the daily cost at `N = 50_000` calls/day **without caching** and **with caching**
# for the model you would use in production (use prices from `PRICES`; try Sonnet 5.5).
# Assume continuous traffic: the 5-minute cache is rewritten ~288 times/day.
# Formula: `prefix × N × p_in` (no cache) vs `prefix × N × p_read + prefix × 288 × p_in × 1.25` (cached).

# %%
# TODO: implement daily_cost(prefix_tokens, other_input, output_tokens, n_calls, model, cached) -> float
def daily_cost(prefix_tokens: int, other_input: int, output_tokens: int, n_calls: int,
               model: str, cached: bool, writes_per_day: int = 288) -> float:
    raise NotImplementedError

# %%
# --- SOLUTION ---
def daily_cost(prefix_tokens: int, other_input: int, output_tokens: int, n_calls: int,
               model: str, cached: bool, writes_per_day: int = 288) -> float:
    p_in, p_out, p_read = PRICES[model]
    p_read = p_read if p_read is not None else p_in * 0.1
    if cached:
        prefix_cost = prefix_tokens * n_calls * p_read + prefix_tokens * writes_per_day * p_in * CACHE_WRITE_MULTIPLIER
    else:
        prefix_cost = prefix_tokens * n_calls * p_in
    rest = other_input * n_calls * p_in + output_tokens * n_calls * p_out
    return (prefix_cost + rest) / 1_000_000


prefix = (r1.usage.cache_creation_input_tokens or 0) or (r2.usage.cache_read_input_tokens or 0)
q_tokens, out_tokens, N = r2.usage.input_tokens, 300, 50_000
for m in (MODELS["haiku"], MODELS["sonnet"], MODELS["opus"]):
    no_c = daily_cost(prefix, q_tokens, out_tokens, N, m, cached=False)
    yes_c = daily_cost(prefix, q_tokens, out_tokens, N, m, cached=True)
    print(f"{m:22s} no cache ${no_c:9.2f}/day   cached ${yes_c:9.2f}/day   savings {1 - yes_c / no_c:5.1%}")
# Note: relative savings grow with the size of the prefix compared with question + output.

# %% [markdown]
# ### Exercise a.3 — Breaking the cache with a timestamp (silent invalidator)
# Repeat two calls, but now the system prompt starts with `f"Current time: {datetime.now().isoformat()}\n"`.
# What happens to `cache_read_input_tokens`? Then propose the fix (where should the time go?).

# %%
# TODO: two calls with a timestamp at the start of the system prompt; compare usage

# %%
# --- SOLUTION ---
for i in range(2):
    sys_with_ts = f"Current time: {datetime.now().isoformat()}\n" + POLICY_MANUAL
    r = call_with_system(sys_with_ts, "What is the refund window for category 3?")
    show_usage(r, f"timestamp call {i + 1}")
    time.sleep(1)
# Expected: both with cache_write > 0 and cache_read = 0 → you pay 1.25× on every request (worse than not caching).
# Fix: the system prompt stays frozen; the time goes at the end, in the user turn:
fixed = call_with_system(POLICY_MANUAL, f"[Current time: {datetime.now().isoformat()}]\nWhat is the refund window for category 3?")
show_usage(fixed, "time in the user turn")  # cache_read > 0 again (if the entry from a.1 is still alive)

# %% [markdown]
# ## (b) Diagnosing and fixing an underspecified system prompt — D2.2 / D2.3
#
# A support-ticket classifier produces inconsistent results. The current system prompt is:
#
# ```text
# Classify this support ticket.
# ```
#
# Expected diagnosis: it is missing **scope** (which categories exist), **format** (free text → not parseable),
# **edge cases** (two problems in one ticket, another language), and **behavior under uncertainty / out of
# scope**. Technique: specification + **structured output** (`output_config.format` with a JSON Schema).
# We use Opus 5.5 at `effort: "low"`: the task is classification, not deep reasoning.

# %%
CATEGORIES = ["billing", "technical_issue", "account_access", "feature_request", "out_of_scope"]

CASES = [
    ("You charged me twice for the October subscription fee.", "billing"),
    ("The app crashes every time I open the monthly report on my phone.", "technical_issue"),
    ("I can't get in: the 2FA code is invalid and I no longer have my old phone.", "account_access"),
    ("It would be great to be able to export reports to Excel.", "feature_request"),
    ("Desde ayer no puedo iniciar sesión y además me han cobrado dos veces. Necesito acceso hoy para ejecutar las nóminas.",
     "account_access"),  # edge case: two problems + another language → the one blocking the customer wins
    ("Can you recommend a good laptop for video editing?", "out_of_scope"),
]

BAD_SYSTEM = "Classify this support ticket."

# %%
def run_baseline():
    hits = 0
    for ticket, expected in CASES:
        r = client.messages.create(
            model=MODELS["opus"], max_tokens=2048, output_config={"effort": "low"},
            system=BAD_SYSTEM, messages=[{"role": "user", "content": ticket}],
        )
        out = text_of(r).strip()
        ok = expected in out.lower()
        hits += ok
        print(f"[{'OK ' if ok else 'BAD'}] expected={expected:20s} output={out[:90]!r}")
    print(f"Baseline: {hits}/{len(CASES)} (the output doesn't even use our labels)")


run_baseline()

# %% [markdown]
# ### Exercise b.1
# Write `GOOD_SYSTEM` (scope, a definition for each category, audience, edge cases, what to do when the
# ticket is ambiguous or out of scope) and a `TICKET_SCHEMA` (JSON Schema with `category` as an enum, `priority`
# P1/P2/P3, `needs_human` boolean, and a short `reason`). Avoid over-constraining: no all-caps "NEVER"
# without explaining why.

# %%
# TODO
GOOD_SYSTEM = "..."
TICKET_SCHEMA = {}

# %%
# --- SOLUTION ---
GOOD_SYSTEM = """You classify support tickets for a payroll SaaS application. Your output is consumed by an
automated routing system, not a person, so return only the schema fields.

Categories:
- billing: charges, invoices, refunds, plan changes.
- technical_issue: errors, unexpected crashes, slowness, or failures of an existing feature.
- account_access: login, password, 2FA, account lockouts, user permissions.
- feature_request: suggestions for new features or changes to a feature that works.
- out_of_scope: requests unrelated to our product.

Edge cases:
- If the ticket mixes several problems, choose the one that prevents the customer from working right now and mention the other in reason.
- Tickets can arrive in any language; classify them the same way.
- priority: P1 if the customer cannot operate (e.g., cannot run payroll), P2 if there is financial or
  functional impact without a full blocker, P3 otherwise.
- If the ticket does not give you enough information to decide between two categories, choose the most likely
  one and set needs_human=true; do not invent facts the ticket does not contain.
- reason: one sentence, in English, at most 25 words."""

TICKET_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": CATEGORIES},
        "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
        "needs_human": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["category", "priority", "needs_human", "reason"],
    "additionalProperties": False,
}

# %% [markdown]
# ### Exercise b.2 — Evaluate the fixed version with structured output
# `output_config.format` guarantees that the first text block is valid JSON according to the schema.
# (Equivalent alternative: `client.messages.parse(..., output_format=PydanticModel)`.)

# %%
def classify(ticket: str) -> dict:
    r = client.messages.create(
        model=MODELS["opus"],
        max_tokens=2048,
        system=GOOD_SYSTEM,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": TICKET_SCHEMA}},
        messages=[{"role": "user", "content": ticket}],
    )
    if r.stop_reason == "refusal":
        return {"category": "REFUSAL", "priority": "-", "needs_human": True, "reason": str(r.stop_details)}
    return json.loads(text_of(r))


hits = 0
for ticket, expected in CASES:
    res = classify(ticket)
    ok = res["category"] == expected
    hits += ok
    print(f"[{'OK ' if ok else 'BAD'}] {res['category']:20s} {res['priority']} human={res['needs_human']!s:5s} {res['reason']}")
print(f"Fixed version: {hits}/{len(CASES)}")
# Reflection (D2.3): if a systematic failure remained on the account_access vs technical_issue boundary,
# the next technique would be few-shot with contrastive examples (in the cacheable prefix), not raising effort.

# %% [markdown]
# ## (c) Effort `low` vs `high` on Opus 5.5 — D2.6 / D2.1
#
# Two short problems with a known answer. Compare accuracy, output tokens, latency, and cost.
# Remember: on Opus 5.5 thinking is always on (do not send `thinking: disabled` or `budget_tokens`);
# `effort` is the control. Default = `medium`.

# %%
PROBLEMS = [
    ("A notebook costs $3.40 and a pen costs $0.85. I buy three times as many pens as notebooks "
     "and spend exactly $47.60. How many notebooks do I buy?", "8"),
    ("How many integers from 1 to 1000 (inclusive) are divisible by 6 or by 15, but not by 10?", "166"),
]
INSTRUCTION = "\nEnd with a final line in this exact format: ANSWER: <number>"

# %% [markdown]
# ### Exercise c.1
# For each problem and each effort level (`low`, `high`), measure latency with `time.perf_counter()`, extract
# the answer with a regex on `ANSWER: (\d+)`, and record `output_tokens` and `estimate_cost(...)`.
# Print a table.

# %%
# TODO: rows = [...]; print a table effort | problem | correct | out_tokens | latency | cost

# %%
# --- SOLUTION ---
rows = []
for effort in ("low", "high"):
    for idx, (prob, answer) in enumerate(PROBLEMS, 1):
        t0 = time.perf_counter()
        r = client.messages.create(
            model=MODELS["opus"], max_tokens=16000, output_config={"effort": effort},
            messages=[{"role": "user", "content": prob + INSTRUCTION}],
        )
        dt = time.perf_counter() - t0
        m = re.search(r"ANSWER:\s*(\d+)", text_of(r))
        got = m.group(1) if m else "?"
        rows.append((effort, idx, got == answer, r.usage.output_tokens, dt, estimate_cost(r.usage, r.model)))

print(f"{'effort':6s} | prob | ok    | out_tok | lat(s) | cost $")
for effort, idx, ok, out, dt, cost in rows:
    print(f"{effort:6s} | {idx:4d} | {ok!s:5s} | {out:7d} | {dt:6.1f} | {cost:.5f}")
# Reading: if both are correct, `high` only adds tokens and latency → a "flat" curve for this workload.
# The real decision is made with a sweep over your eval (including the hard tail), not with 2 cases.

# %% [markdown]
# ## (d) Budgeting context with `count_tokens` — D2.4
#
# You have a budget of **6,000 input tokens** per request (for latency and cost). Components:
# the system prompt (the manual from (a)), 5 retrieved documents with a relevance score, and the question.
# Use `client.messages.count_tokens` (it counts with the model's real tokenizer; do not use tiktoken).

# %%
DOCS = [  # (retriever relevance score, text)
    (0.91, "Policy 03: refunds within 13 calendar days with an order number. " * 20),
    (0.84, "Policy 07: amounts > 700 EUR require a human supervisor. " * 20),
    (0.42, "History of the ACME company, founded in 1987 in Valladolid. " * 40),
    (0.38, "Catalog of seasonal gardening products. " * 40),
    (0.77, "Exceptions: premium customers get 5 additional days. " * 20),
]
QUESTION = "I'm a premium customer and I bought this 16 days ago (category 3). Will you refund my money?"
BUDGET = 6_000


def count(system: str | None, user_text: str, model: str = MODELS["opus"]) -> int:
    kwargs = {"model": model, "messages": [{"role": "user", "content": user_text}]}
    if system:
        kwargs["system"] = system
    return client.messages.count_tokens(**kwargs).input_tokens

# %% [markdown]
# ### Exercise d.1
# 1. Count the tokens of the system prompt alone, of each document, and of the full request.
# 2. Implement `fit_to_budget(docs)` that drops the **lowest-relevance** documents until the request fits in `BUDGET`
#    (never trim the system prompt or the question). Return the chosen docs and the counted total.
# 3. Reflect: should the ~3K-token system prompt count toward the "expensive" budget? (Hint: it is cached.)

# %%
# TODO: implement fit_to_budget

# %%
# --- SOLUTION ---
def build_user(docs) -> str:
    body = "\n\n".join(f"<doc score={s}>\n{t}\n</doc>" for s, t in docs)
    return f"{body}\n\nQuestion: {QUESTION}"


sys_tokens = count(None, POLICY_MANUAL)  # approx.: system prompt sent as a message (includes a small overhead)
print(f"system ≈ {sys_tokens} tok")
for s, t in DOCS:
    print(f"doc score={s:.2f} ≈ {count(None, t)} tok")


def fit_to_budget(docs):
    chosen = sorted(docs, key=lambda d: d[0], reverse=True)
    total = count(POLICY_MANUAL, build_user(chosen))
    while total > BUDGET and chosen:
        chosen = chosen[:-1]  # drop the lowest-relevance doc
        total = count(POLICY_MANUAL, build_user(chosen))
    return chosen, total


chosen, total = fit_to_budget(DOCS)
print(f"Chosen docs: {[s for s, _ in chosen]} → total {total} tok (budget {BUDGET})")
# Reflection: the system prompt sits in the cached prefix (0.05×-0.1× after the 1st call), so the budget
# that matters for cost is mostly the variable part. For latency, the total does count.
# Also: trim by measured relevance (retriever score / recall), not by size.
