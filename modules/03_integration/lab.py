# %% [markdown]
# # Lab 03 — Integration: idempotency, retries, retrieval, and least privilege
#
# **Goal.** Practice in code the controls that domain D3 asks you to choose on the exam:
#
# | Part | What you build | Blueprint objectives |
# |---|---|---|
# | A | Agent with a manual Messages API loop and two `strict` tools; `create_refund` with an idempotency-key store; simulated timeout + retry **without** duplicating the refund | D3.8, D3.1, D3.2 |
# | B | Error-handling chain `RateLimitError → APIStatusError → APIConnectionError` with exponential backoff + jitter and a single owner of retries | D3.8 |
# | C | Mini retrieval comparison: full corpus in context vs. keyword top-k vs. chunks with a "contextual" header (accuracy, tokens, and cost) | D3.5, D3.3 |
# | D | Least-privilege checker over `artifacts/overprivileged_agent_config.json` | D3.1, D3.2 |
#
# **Estimated cost:** on the order of **USD 0.10–0.40** (≈ 20 short calls to `claude-opus-5-5` with `effort: "low"`). Parts B (simulation) and D do not call the API.
#
# **API rules the lab follows:** `tool_choice` set to `auto` (forcing a tool returns 400 on Opus 5.5), tools with `strict: True` and `additionalProperties: False`, no `temperature`, no disabled `thinking`; assistant content is passed back unchanged in the history.

# %%
import hashlib
import json
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

# Locate the repo root (works both as a script and as a notebook)
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "tools" / "claude_helpers.py").exists())
sys.path.insert(0, str(ROOT))

import anthropic
from tools.claude_helpers import MODELS, client, estimate_cost, require_key, show_usage, text_of

require_key()
MODEL = MODELS["opus"]
ARTIFACTS = ROOT / "modules" / "03_integration" / "artifacts"
print("Model:", MODEL, "| artifacts:", ARTIFACTS)

# %% [markdown]
# ---
# ## Part A — Side-effecting tool and idempotency (D3.8)
#
# We simulate `payments-api`, a **legacy backend without `Idempotency-Key` support** that does store a `client_reference` and lets you search by it. Its "network" can lose the response **after** the refund has been created: exactly what happens when the client timeout (8 s) is shorter than the backend p99 (11.4 s) in `artifacts/throughput_error_trace.log`.

# %%
class ClientTimeout(Exception):
    """The client stopped waiting; the server MAY have applied the side effect."""


class FakePaymentsAPI:
    def __init__(self):
        self.ledger: list[dict] = []
        self.drop_next_responses = 0  # number of responses "lost" after the server commits

    def post_refund(self, *, order_id: str, amount_usd: float, reason: str, client_reference: str | None = None) -> dict:
        refund = {
            "refund_id": f"rf_{len(self.ledger) + 1:04d}",
            "order_id": order_id,
            "amount_usd": round(amount_usd, 2),
            "reason": reason,
            "client_reference": client_reference,
            "status": "succeeded",
        }
        self.ledger.append(refund)  # the side effect has already happened...
        if self.drop_next_responses > 0:  # ...but the response never reaches the client
            self.drop_next_responses -= 1
            raise ClientTimeout("client timeout after 8 s (the server did process the request)")
        return dict(refund)

    def find_by_reference(self, client_reference: str) -> dict | None:
        return next((dict(r) for r in self.ledger if r["client_reference"] == client_reference), None)


def naive_create_refund(api: FakePaymentsAPI, *, order_id, amount_usd, reason, max_attempts=3) -> dict:
    """What the harness in the trace does: retry blindly after a timeout."""
    for attempt in range(1, max_attempts + 1):
        try:
            return api.post_refund(order_id=order_id, amount_usd=amount_usd, reason=reason)
        except ClientTimeout as e:
            print(f"  [naive] attempt {attempt}: {e} -> retry")
    return {"status": "unknown"}


api = FakePaymentsAPI()
api.drop_next_responses = 1
print(naive_create_refund(api, order_id="A-55120", amount_usd=89.90, reason="damaged_item"))
print("Refunds in the ledger:", len(api.ledger), "<- duplicate")

# %% [markdown]
# ### Exercise A1 — idempotency store in the harness
#
# Implement `create_refund_idempotent` so that **neither** a transport retry **nor** a re-issue by the model (new `tool_use.id`, same intent) duplicates the side effect:
#
# 1. The **harness** generates the key from the business intent (`ticket_id`, `order_id`, amount), **not** from `tool_use.id`.
# 2. If the key already has a `succeeded` result in the store → return that result (`replayed: True`) without calling the backend.
# 3. Mark the key as `pending` before calling. After a `ClientTimeout` (or if you find the key `pending` from an earlier call), **reconcile** with `find_by_reference` before sending again.
# 4. If you run out of attempts without knowing the status, return `status: "unknown"` (not "error"): that way the model doesn't retry it like an ordinary failure.

# %%
class IdempotencyStore:
    """In production: a table with a TTL (e.g., 24 h) and conditional writes. Here, a dict."""

    def __init__(self):
        self._data: dict[str, dict] = {}

    def get(self, key: str) -> dict | None:
        return self._data.get(key)

    def put(self, key: str, record: dict) -> None:
        self._data[key] = record


def business_key(ticket_id: str, order_id: str, amount_usd: float) -> str:
    raw = f"{ticket_id}|{order_id}|{amount_usd:.2f}"
    return "refund:" + hashlib.sha256(raw.encode()).hexdigest()[:16]


def create_refund_idempotent(api: FakePaymentsAPI, store: IdempotencyStore, *, ticket_id: str,
                             order_id: str, amount_usd: float, reason: str, max_attempts: int = 3) -> dict:
    # TODO: implement steps 1-4 above
    raise NotImplementedError


# %%
# --- SOLUTION ---
def create_refund_idempotent(api: FakePaymentsAPI, store: IdempotencyStore, *, ticket_id: str,
                             order_id: str, amount_usd: float, reason: str, max_attempts: int = 3) -> dict:
    key = business_key(ticket_id, order_id, amount_usd)
    previous = store.get(key)
    if previous and previous["status"] == "succeeded":
        return {**previous["result"], "replayed": True}

    store.put(key, {"status": "pending"})
    must_reconcile = previous is not None  # an earlier call was left "pending"
    for attempt in range(1, max_attempts + 1):
        if must_reconcile:
            existing = api.find_by_reference(key)
            if existing:
                store.put(key, {"status": "succeeded", "result": existing})
                return {**existing, "replayed": True}
        try:
            result = api.post_refund(order_id=order_id, amount_usd=amount_usd, reason=reason, client_reference=key)
            store.put(key, {"status": "succeeded", "result": result})
            return result
        except ClientTimeout as e:
            print(f"  [idempotent] attempt {attempt}: {e} -> reconcile before retrying")
            must_reconcile = True
    return {"status": "unknown", "idempotency_key": key,
            "message": "Status unknown: do not retry; check the refund status later."}


api = FakePaymentsAPI()
store = IdempotencyStore()
api.drop_next_responses = 1
r1 = create_refund_idempotent(api, store, ticket_id="T-77", order_id="A-55120", amount_usd=89.90, reason="damaged_item")
r2 = create_refund_idempotent(api, store, ticket_id="T-77", order_id="A-55120", amount_usd=89.90, reason="damaged_item")  # re-issue
print(r1, r2, sep="\n")
assert len(api.ledger) == 1, "duplicated side effect!"
print("Refunds in the ledger:", len(api.ledger), "<- no duplicate")

# %% [markdown]
# ### Exercise A2 — agent with a manual loop and two `strict` tools
#
# The agent has **only** the two tools it needs (D3.1). Notice what the model does **not** decide (D3.2):
# - `customer_id` and `ticket_id` come from the authenticated **session**, not from the tool input.
# - The USD 200 cap and order ownership are enforced in code, not in the prompt.
# - `get_order` returns a **projection** (the fields needed), not the full order with payment data.
#
# We inject a timeout on the first backend call and, when the run finishes, re-execute the same intent to simulate the model re-issuing the tool call.

# %%
ORDERS = {
    "A-55120": {"customer_id": "C-1001", "status": "delivered", "total_usd": 89.90,
                "items": ["Lumo floor lamp"], "delivered_at": "2026-11-15",
                "card_last4": "4242", "internal_notes": "VIP customer; do not offer a coupon"},
    "B-20001": {"customer_id": "C-2002", "status": "in_transit", "total_usd": 310.00,
                "items": ["Nube 3-seat sofa"], "delivered_at": None,
                "card_last4": "1881", "internal_notes": ""},
}
MAX_REFUND_USD = 200.0

AGENT_TOOLS = [
    {
        "name": "get_order",
        "description": "Returns the status, total amount, items, and delivery date of an order belonging to the authenticated customer.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "Order ID, e.g., A-55120"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_refund",
        "description": ("Issues a refund on a DELIVERED order belonging to the authenticated customer. Maximum USD 200 and never "
                        "more than the order total. Idempotent: repeating the same request does not duplicate the refund."),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "amount_usd": {"type": "number", "description": "Amount in USD with 2 decimal places"},
                "reason": {"type": "string", "enum": ["damaged_item", "late_delivery", "not_received", "other"]},
            },
            "required": ["order_id", "amount_usd", "reason"],
            "additionalProperties": False,
        },
    },
]


def execute_tool(name: str, tool_input: dict, session: dict) -> tuple[str, bool]:
    """Returns (content, is_error). Identity ALWAYS comes from the session."""
    order = ORDERS.get(tool_input.get("order_id", ""))
    if order is None or order["customer_id"] != session["customer_id"]:
        return "Error: order not found for this customer.", True  # doesn't reveal whether it exists for someone else
    if name == "get_order":
        projection = {k: order[k] for k in ("status", "total_usd", "items", "delivered_at")}
        return json.dumps({"order_id": tool_input["order_id"], **projection}, ensure_ascii=False), False
    if name == "create_refund":
        amount = round(float(tool_input["amount_usd"]), 2)
        if order["status"] != "delivered":
            return "Error: only delivered orders can be refunded.", True
        if amount <= 0 or amount > min(MAX_REFUND_USD, order["total_usd"]):
            return f"Error: amount out of range (max {min(MAX_REFUND_USD, order['total_usd'])} USD). Escalate to a human.", True
        result = create_refund_idempotent(session["payments"], session["idem_store"], ticket_id=session["ticket_id"],
                                          order_id=tool_input["order_id"], amount_usd=amount, reason=tool_input["reason"])
        return json.dumps(result, ensure_ascii=False), False
    return f"Error: unknown tool {name}", True


SYSTEM_AGENT = ("You are the Andina Retail support assistant. You can look up orders for the authenticated customer and "
                "issue refunds of up to USD 200 on delivered orders. Always look up the order before issuing a "
                "refund. If a tool result reports status 'unknown', do not repeat the action: tell the customer "
                "that it is being verified. Reply in English, in 2-3 sentences.")


def run_agent(user_text: str, session: dict, max_turns: int = 6):
    messages = [{"role": "user", "content": user_text}]
    response = None
    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM_AGENT,
            tools=AGENT_TOOLS,  # default tool_choice = auto
            messages=messages,
            output_config={"effort": "low"},
        )
        show_usage(response, f"turn {turn}")
        messages.append({"role": "assistant", "content": response.content})  # unchanged (thinking included)
        if response.stop_reason != "tool_use":
            break
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                content, is_error = execute_tool(block.name, block.input, session)
                print(f"  -> {block.name}({json.dumps(block.input, ensure_ascii=False)}) = {content[:160]}")
                tool_results.append({"type": "tool_result", "tool_use_id": block.id,
                                     "content": content, "is_error": is_error})
        messages.append({"role": "user", "content": tool_results})
    return response, messages


# %%
session = {"customer_id": "C-1001", "ticket_id": "T-9001",
           "payments": FakePaymentsAPI(), "idem_store": IdempotencyStore()}
session["payments"].drop_next_responses = 1  # the first POST is "lost" after the server commits it

final, history = run_agent("Hi, order A-55120 arrived with the lamp broken. I'd like a full refund, please.", session)
print("\nFinal answer:", text_of(final))

# Simulate the model (or another worker) re-issuing the same intent with a different tool_use.id
print("\nRe-issue:", execute_tool("create_refund", {"order_id": "A-55120", "amount_usd": 89.90, "reason": "damaged_item"}, session))
print("Ledger:", session["payments"].ledger)
assert len(session["payments"].ledger) <= 1, "duplicated side effect!"

# %% [markdown]
# **Think about it (D3.8):** what would happen if the key were `tool_use.id`? And if the model computed the amount with different decimals (89.9 vs. 89.90)? That is why the key is normalized (`:.2f`) and derived from the business intent.

# %% [markdown]
# ---
# ## Part B — Error chain and backoff (D3.8)
#
# Rules (from the SDK docs and the error-code docs):
# - The SDK already retries connection errors, 408, 409, 429, and ≥ 500 (default `max_retries=2`). If you add your own wrapper, **disable** the SDK's retries for that call (`client.with_options(max_retries=0)`) or you'll get 3 × N attempts.
# - `except` order: from specific to general. `RateLimitError` is a subclass of `APIStatusError`; `APIConnectionError` (includes `APITimeoutError`) is a separate branch.
# - 429: honor `retry-after`. A **spend cap** 429 carries no `retry-after` and retrying doesn't fix it (`error.details.error_code == "enforced_spend_limit_reached"`; *⚠️ Verify in the docs*).
# - ≥ 500 / 529 `overloaded_error`: retry with backoff. Other 4xx: don't retry.
# - Exponential backoff with **full jitter** so the trace's 40 workers don't synchronize.
#
# ### Exercise B1
# Complete `call_with_backoff`. It takes the function to call (e.g., `safe_client.messages.create`) and an injectable `sleep` so you can test it without waiting.

# %%
def full_jitter(attempt: int, base: float = 1.0, cap: float = 30.0) -> float:
    return random.uniform(0, min(cap, base * 2 ** (attempt - 1)))


def retry_after_seconds(err: anthropic.APIStatusError) -> float | None:
    value = err.response.headers.get("retry-after") if err.response is not None else None
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


def is_spend_cap(err: anthropic.APIStatusError) -> bool:
    body = err.body if isinstance(err.body, dict) else {}
    details = (body.get("error") or {}).get("details") or {}
    return details.get("error_code") == "enforced_spend_limit_reached"


def call_with_backoff(fn, *, max_attempts: int = 5, sleep=time.sleep, **kwargs):
    # TODO: try fn(**kwargs); except RateLimitError -> except APIStatusError -> except APIConnectionError
    raise NotImplementedError


# %%
# --- SOLUTION ---
def call_with_backoff(fn, *, max_attempts: int = 5, sleep=time.sleep, **kwargs):
    for attempt in range(1, max_attempts + 1):
        try:
            return fn(**kwargs)
        except anthropic.RateLimitError as e:  # 429 (subclass of APIStatusError: goes first)
            if is_spend_cap(e):
                raise  # retrying won't help until access is restored
            ra = retry_after_seconds(e)
            delay = (ra + random.uniform(0, 1)) if ra is not None else full_jitter(attempt)
            kind = f"429 retry-after={ra}"
        except anthropic.APIStatusError as e:  # all other HTTP status codes
            if e.status_code < 500:
                raise  # 400/401/403/404/413...: fix the request, don't retry
            delay, kind = full_jitter(attempt), f"{e.status_code}"
        except anthropic.APIConnectionError as e:  # network / timeout (APITimeoutError is a subclass)
            # Safe here because messages.create has no external side effects. For a side-effecting
            # tool, retry a timeout ONLY with an idempotency key (Part A).
            delay, kind = full_jitter(attempt), type(e).__name__
        if attempt == max_attempts:
            raise RuntimeError(f"Exhausted {max_attempts} attempts (last: {kind})")
        print(f"  attempt {attempt}: {kind} -> wait {delay:.2f}s")
        sleep(delay)


# %% [markdown]
# ### Offline test with fabricated errors (no cost)
# We build real SDK exceptions with simulated HTTP responses. The `anthropic` 1.x SDK uses `httpx2`; if your version uses `httpx`, the fallback import covers it (if the exception signatures change, *⚠️ Verify in the docs* for the SDK).

# %%
try:
    import httpx2 as _httpx
except ImportError:  # SDK 0.x
    import httpx as _httpx

_REQ = _httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def fake_status_error(status: int, headers: dict | None = None, body: dict | None = None):
    resp = _httpx.Response(status, headers=headers or {}, request=_REQ)
    cls = {429: anthropic.RateLimitError, 400: anthropic.BadRequestError}.get(
        status, anthropic.InternalServerError if status >= 500 else anthropic.APIStatusError)
    return cls(f"simulated {status}", response=resp, body=body)


def scripted(outcomes):
    """Returns a function that raises/returns the outcomes in order."""
    it = iter(outcomes)

    def fn(**_):
        o = next(it)
        if isinstance(o, Exception):
            raise o
        return o
    return fn


fake_sleep = lambda s: None  # noqa: E731  (we don't actually wait)
ok = call_with_backoff(scripted([
    fake_status_error(429, {"retry-after": "3"}),
    fake_status_error(529, body={"type": "error", "error": {"type": "overloaded_error"}}),
    anthropic.APIConnectionError(request=_REQ),
    "response OK",
]), sleep=fake_sleep)
print("Result:", ok)

try:
    call_with_backoff(scripted([fake_status_error(400)]), sleep=fake_sleep)
except anthropic.BadRequestError:
    print("400 -> not retried (correct)")

# %% [markdown]
# ### Real call with a single owner of retries

# %%
safe_client = client.with_options(max_retries=0, timeout=60.0)  # our wrapper is the only one that retries
resp = call_with_backoff(safe_client.messages.create, model=MODEL, max_tokens=2000,
                         output_config={"effort": "low"},
                         messages=[{"role": "user", "content": "Say 'ok' and nothing else."}])
show_usage(resp, "call with backoff")
print("request_id for logs:", resp._request_id)

# %% [markdown]
# ### Bonus — minimal circuit breaker
# After `threshold` consecutive failures it opens: calls fail fast (or go to the fallback) for `cooldown` seconds; then it lets one probe through (half-open).

# %%
class CircuitBreaker:
    def __init__(self, threshold: int = 5, cooldown: float = 30.0, clock=time.monotonic):
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.failures, self.opened_at = 0, None

    def call(self, fn, *args, fallback=None, **kwargs):
        if self.opened_at is not None:
            if self.clock() - self.opened_at < self.cooldown:
                if fallback:
                    return fallback(*args, **kwargs)
                raise RuntimeError("circuit open")
            self.opened_at = None  # half-open: one probe
        try:
            result = fn(*args, **kwargs)
            self.failures = 0
            return result
        except Exception:
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = self.clock()
            raise


# %% [markdown]
# ---
# ## Part C — Retrieval architecture in miniature (D3.5, D3.3)
#
# A corpus of 15 multi-country policy fragments. Each fragment has its `text` (what a normal chunk would contain) and a short `context` (what the *contextual retrieval* step would generate: ≈ 50–100 tokens that situate the chunk within its document; here it is pre-written to save cost).
#
# Strategies:
# 1. **Full corpus in context** (title + text, in the system prompt with `cache_control`).
# 2. **Keyword top-k over "bare" chunks** (`text`).
# 3. **Keyword top-k over chunks with a contextual header** (`context + text`), like *contextual BM25* in miniature.

# %%
CORPUS = [
    ("dev_mx", "Mexico return policy (2026). Section: deadline to request a return.",
     "The customer has 30 calendar days from delivery to request a return. Electronic products must be returned sealed."),
    ("dev_co", "Colombia return policy (2026). Section: right of withdrawal.",
     "The period to request a return is 5 business days from delivery, under the right of withdrawal."),
    ("dev_es", "Spain return policy (2026). Section: withdrawal period.",
     "The customer has 14 calendar days from delivery to request a withdrawal. During the Christmas campaign the period is extended until January 15."),
    ("gar_es", "Warranty for electronic products in Spain.",
     "The legal warranty is 3 years from delivery. During the first 2 years the defect is presumed to have existed already."),
    ("gar_mx", "Warranty for electronic products in Mexico.",
     "The warranty covers manufacturing defects for 12 months. It does not cover liquid or impact damage."),
    ("env_mx", "Shipping in Mexico. Section: rates and delivery times.",
     "Orders over 999 MXN ship free. Standard delivery takes 3 to 5 business days."),
    ("env_es", "Shipping in Spain. Section: rates.",
     "Orders over 49 EUR ship free. Shipments to the Canary Islands carry a 9 EUR surcharge."),
    ("reemb_metodo", "Refunds (all countries). Section: payment method and timing.",
     "The refund is issued to the same payment method used for the purchase within 10 days of receiving the returned product."),
    ("reemb_limite", "Support agent handbook. Section: refund authorization limits.",
     "A tier-1 agent can approve refunds of up to 200 USD; above that, a supervisor's approval is required."),
    ("sla_estandar", "Support SLA for Standard plan customers.",
     "First-response time is 24 hours on business days."),
    ("sla_premium", "Support SLA for Premium plan customers.",
     "First-response time is 2 hours during business hours and 8 hours outside them."),
    ("fid_es", "Andina Club loyalty program in Spain.",
     "Each euro spent earns 1 point, and 100 points equal a 1 EUR discount. Points expire after 18 months."),
    ("fid_mx", "Andina Club loyalty program in Mexico.",
     "Every 10 MXN spent earns 1 point. Points expire after 12 months."),
    ("priv", "Privacy policy. Section: retention of recordings.",
     "Call recordings are kept for 90 days and then deleted automatically."),
    ("api", "Orders API integration guide. Section: usage limits.",
     "Each API client can make 600 requests per minute; above that it receives a 429 with the retry-after header."),
]

# (question, id of the correct chunk, expected text, texts that reveal confusion)
QUESTIONS = [
    ("In Spain, how many days does the customer have to request a return on an order?", "dev_es", "14", ["30 days", "5 days"]),
    ("How long is the warranty on an electronic product bought in Mexico?", "gar_mx", "12 months", ["3 years"]),
    ("When do loyalty points expire in Mexico?", "fid_mx", "12 months", ["18 months"]),
    ("Up to what amount can a tier-1 agent approve a refund?", "reemb_limite", "200", []),
    ("What is the first-response time for a Premium customer?", "sla_premium", "2 hours", ["24 hours"]),
]
TOP_K = 2

STOPWORDS = set("the a an of in on at to for from by with and or that this is are be as it its their "
                "what which who how many much when where up do does did can has have there".split())


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def terms(s: str) -> set[str]:
    """Tokens without accents or stopwords, with poor man's 'stemming': first 6 characters."""
    return {w[:6] for w in re.findall(r"[a-z0-9]+", norm(s)) if w not in STOPWORDS and len(w) > 1}


def keyword_top_k(question: str, chunks: list[tuple[str, str]], k: int = TOP_K) -> list[tuple[str, str]]:
    """chunks = [(id, indexed_body)]. Score = number of question terms present. Ties: corpus order."""
    q = terms(question)
    order = sorted(range(len(chunks)), key=lambda i: (-len(q & terms(chunks[i][1])), i))
    return [chunks[i] for i in order[:k]]


# %% [markdown]
# ### Exercise C1 — contextual index and recall@k (no API)
# 1. Build `NAIVE_CHUNKS` (`text` only) and `CONTEXTUAL_CHUNKS` (`context` + newline + `text`).
# 2. Implement `recall_at_k(chunks)`: the fraction of questions whose correct chunk is in the top-k.

# %%
NAIVE_CHUNKS: list[tuple[str, str]] = []       # TODO
CONTEXTUAL_CHUNKS: list[tuple[str, str]] = []  # TODO


def recall_at_k(chunks, k: int = TOP_K) -> float:
    # TODO
    raise NotImplementedError


# %%
# --- SOLUTION ---
NAIVE_CHUNKS = [(cid, text) for cid, _ctx, text in CORPUS]
CONTEXTUAL_CHUNKS = [(cid, f"{ctx}\n{text}") for cid, ctx, text in CORPUS]


def recall_at_k(chunks, k: int = TOP_K) -> float:
    hits = 0
    for question, gold, *_ in QUESTIONS:
        retrieved = [cid for cid, _ in keyword_top_k(question, chunks, k)]
        hits += gold in retrieved
        print(f"  {gold:<13} -> {retrieved}{'' if gold in retrieved else '   <-- MISS'}")
    return hits / len(QUESTIONS)


print("Naive:");      r_naive = recall_at_k(NAIVE_CHUNKS)
print("Contextual:"); r_ctx = recall_at_k(CONTEXTUAL_CHUNKS)
print(f"recall@{TOP_K}: naive={r_naive:.0%}  contextual={r_ctx:.0%}")

# %% [markdown]
# Also notice the naive approach's "misleading" hits: for the Mexico loyalty question it retrieves **both** chunks (Spain 18 months and Mexico 12 months) but with no country label, so the model cannot tell which one applies. High recall ≠ useful context.
#
# ### Exercise C2 — answer with Claude and measure correctness, tokens, and cost (≈ 15 calls)

# %%
QA_INSTRUCTIONS = ("Answer the QUESTION using ONLY the CONTEXT. Answer in a single sentence with the exact "
                   "figure. If the context does not let you determine the answer with certainty for the specific "
                   "case asked about (country, plan, etc.), reply exactly NOT_SURE.")
FULL_CORPUS_TEXT = "\n\n".join(f"[{cid}] {ctx}\n{text}" for cid, ctx, text in CORPUS)


def answer(question: str, context_text: str, *, context_in_system: bool):
    if context_in_system:  # stable prefix -> cacheable (a corpus this small may not reach the minimum cacheable length)
        system = [{"type": "text", "text": QA_INSTRUCTIONS},
                  {"type": "text", "text": "CONTEXT:\n" + context_text, "cache_control": {"type": "ephemeral"}}]
        user = f"QUESTION: {question}"
    else:
        system = QA_INSTRUCTIONS
        user = f"CONTEXT:\n{context_text}\n\nQUESTION: {question}"
    r = client.messages.create(model=MODEL, max_tokens=2000, system=system,
                               messages=[{"role": "user", "content": user}],
                               output_config={"effort": "low"})
    return text_of(r).strip(), r


def is_correct(ans: str, expected: str, wrong: list[str]) -> bool:
    a = norm(ans)
    return norm(expected) in a and "not_sure" not in a and not any(norm(w) in a for w in wrong)


def run_strategy(name: str):
    correct, tokens_in, cost = 0, 0, 0.0
    for question, _gold, expected, wrong in QUESTIONS:
        if name == "full_context":
            ans, r = answer(question, FULL_CORPUS_TEXT, context_in_system=True)
        else:
            chunks = NAIVE_CHUNKS if name == "naive_top_k" else CONTEXTUAL_CHUNKS
            ctx = "\n\n".join(body for _cid, body in keyword_top_k(question, chunks))
            ans, r = answer(question, ctx, context_in_system=False)
        ok_ = is_correct(ans, expected, wrong)
        correct += ok_
        u = r.usage
        tokens_in += u.input_tokens + (u.cache_read_input_tokens or 0) + (u.cache_creation_input_tokens or 0)
        cost += estimate_cost(u, r.model)
        print(f"  [{'OK' if ok_ else 'X '}] {ans[:110]}")
    return {"strategy": name, "accuracy": correct / len(QUESTIONS), "input_tokens": tokens_in, "cost_usd": cost}


results = []
for strategy in ("full_context", "naive_top_k", "contextual_top_k"):
    print(f"\n== {strategy} ==")
    results.append(run_strategy(strategy))

print(f"\n{'strategy':<18}{'accuracy':>9}{'tokens in':>11}{'cost USD':>11}")
for row in results:
    print(f"{row['strategy']:<18}{row['accuracy']:>9.0%}{row['input_tokens']:>11}{row['cost_usd']:>11.4f}")

# %% [markdown]
# **Expected reading (may vary somewhat between runs):**
# - *full_context* gets everything right: the corpus (~1k tokens) fits with room to spare. Anthropic's rule: below ~200k tokens, try the full corpus with prompt caching before building RAG.
# - *naive_top_k* fails where the correct chunk isn't retrieved (Spain/returns, Mexico/warranty) or is retrieved alongside another country's chunk with no label → `NOT_SURE` or an answer for the wrong country.
# - *contextual_top_k* retrieves the correct chunk first, with its country: fewer tokens than the full corpus and the same accuracy **on this corpus**. At real scale (millions of tokens) it is the viable option; add contextual embeddings, contextual BM25, *rank fusion*, and reranking.
# - Typical exam question (D3.3): if the binding constraint were cost per query with a huge corpus, which lever would you pull first? And if it were accuracy with recall already high?

# %% [markdown]
# ---
# ## Part D — Least-privilege checker (D3.1, D3.2) — no API
#
# We load the artifact. Each declared task has `needs` and each tool/MCP server has `grants`, in the format `resource:action:qualifier`. Action priority: **REMOVE > SCOPE_DOWN > REPLACE > MONITOR**.
#
# ### Exercise D1
# Implement `classify_tool(item, needs)` and return the list of actions sorted by priority:
# - **REMOVE** if no `grant` shares `resource:action` with any `need` (and in that case add nothing else).
# - **SCOPE_DOWN** if any grant that matches on `resource:action` has a qualifier different from the one needed (e.g., `*`), or if it grants `resource:action` families that no task needs.
# - **REPLACE** if `avg_result_tokens` > `RESULT_TOKEN_BUDGET` (a context-inefficient pattern: projection, a narrow tool, or filtering in code).
# - **MONITOR** only if none of the above applies.

# %%
CONFIG = json.loads((ARTIFACTS / "overprivileged_agent_config.json").read_text(encoding="utf-8"))
NEEDS = [n for task in CONFIG["declared_tasks"] for n in task["needs"]]
ITEMS = [{**t, "kind": "tool"} for t in CONFIG["tools"]] + [{**m, "kind": "mcp_server"} for m in CONFIG["mcp_servers"]]
PRIORITY = ["REMOVE", "SCOPE_DOWN", "REPLACE", "MONITOR"]
RESULT_TOKEN_BUDGET = 5000


def family(cap: str) -> str:
    return ":".join(cap.split(":")[:2])


def qualifier(cap: str) -> str:
    parts = cap.split(":")
    return parts[2] if len(parts) > 2 else "*"


def classify_tool(item: dict, needs: list[str]) -> list[str]:
    # TODO
    raise NotImplementedError


# %%
# --- SOLUTION ---
def classify_tool(item: dict, needs: list[str]) -> list[str]:
    grants = item.get("grants", [])
    need_families = {family(n) for n in needs}
    matched = [(g, n) for g in grants for n in needs if family(g) == family(n)]
    if not matched:
        return ["REMOVE"]
    actions = set()
    if any(qualifier(g) != qualifier(n) for g, n in matched) or any(family(g) not in need_families for g in grants):
        actions.add("SCOPE_DOWN")
    if item.get("avg_result_tokens", 0) > RESULT_TOKEN_BUDGET:
        actions.add("REPLACE")
    return sorted(actions, key=PRIORITY.index) or ["MONITOR"]


# %% [markdown]
# ### AuthN/AuthZ and reliability findings (provided)
# These are not "remove the tool": they concern identity and secrets posture (D3.2) and side-effect controls (D3.8).

# %%
SECRET_KEY_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)", re.I)
INLINE_CRED_RE = re.compile(r"(x-api-key|authorization|bearer|api[_ ]?key)\s*[:=]", re.I)


def auth_findings(config: dict) -> list[str]:
    out = []
    auth = config.get("auth", {})
    if auth.get("mode") == "service_account" and not auth.get("on_behalf_of_user"):
        out.append(f"D3.2 Service account '{auth.get('principal')}' with roles {auth.get('roles')} instead of "
                   "acting on behalf of the customer -> privilege escalation / confused deputy.")
    if auth.get("token_lifetime") == "non_expiring":
        out.append("D3.2 Non-expiring credential -> short-lived, rotatable credentials.")
    if INLINE_CRED_RE.search(config.get("system_prompt_excerpt", "")):
        out.append("D3.2 Credential in the system prompt -> remove it from the context; the harness/proxy injects it.")
    for item in config.get("tools", []):
        secrets = [k for k in (item.get("env") or {}) if SECRET_KEY_RE.search(k)]
        if secrets:
            out.append(f"D3.2 '{item['name']}': secrets {secrets} in the sandbox environment -> vault with "
                       "egress substitution, or a custom tool executed by the orchestrator.")
        if item.get("side_effect") and item.get("idempotency_key") == "none":
            out.append(f"D3.8 '{item['name']}' has side effects and uses no idempotency key "
                       f"(timeout {item.get('client_timeout_s')}s, retries {item.get('retries')}).")
    for m in config.get("mcp_servers", []):
        if m.get("authorization_token") and m.get("token_shared_across_tenants"):
            out.append(f"D3.2 MCP '{m['name']}': long-lived token shared across tenants -> per-user/tenant token "
                       "(OAuth) and a tool allowlist in the mcp_toolset.")
    return out


# %%
print(f"{'item':<22}{'kind':<12}{'actions':<28}{'tokens/result':>16}")
report = {}
for item in ITEMS:
    actions = classify_tool(item, NEEDS)
    report[item["name"]] = actions
    print(f"{item['name']:<22}{item['kind']:<12}{', '.join(actions):<28}{item.get('avg_result_tokens', '-'):>16}")

print("\nAdditional findings:")
for f in auth_findings(CONFIG):
    print(" -", f)

EXPECTED = {
    "get_order": ["SCOPE_DOWN", "REPLACE"], "search_kb": ["MONITOR"], "create_refund": ["SCOPE_DOWN"],
    "run_sql": ["REMOVE"], "export_customers_csv": ["REMOVE"], "send_email": ["REMOVE"], "bash": ["REMOVE"],
    "create_ticket": ["MONITOR"], "crm": ["REMOVE"],
}
assert report == EXPECTED, f"Check your checker:\n{report}"
print("\nChecker OK: matches the resolution in the README (section 4).")

# %% [markdown]
# ### Wrap-up
# - The checker reproduces the exam's order: remove first, then scope down, then change the shape, and only at the end monitor.
# - Notice that `create_refund` survives (task T3 needs it) but **scoped down** and with **idempotency**: least privilege and reliability reinforce each other.
# - Next step: answer the questions in `question_bank/d3.json` using the artifacts in `artifacts/`.
