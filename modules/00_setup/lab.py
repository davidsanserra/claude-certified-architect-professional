# %% [markdown]
# # Lab 00 · First steps with the API (and reading the bill)
#
# **Objective:** verify the environment and build the habit the exam rewards in D2.4 / D4.6:
# check the `usage`, caching, and cost of every call instead of guessing at them.
#
# **Estimated cost:** < USD 0.05.

# %%
from tools.claude_helpers import client, MODELS, ask, show_usage, text_of, require_key

require_key()

# %% [markdown]
# ## 1. Which models can my account see?
# The Models API returns the maximum context (`max_input_tokens`) and maximum output (`max_tokens`) live:
# don't memorize figures that can change; look them up.

# %%
for model_id in MODELS.values():
    try:
        m = client.models.retrieve(model_id)
        print(f"{m.id:<22} context={getattr(m, 'max_input_tokens', '?'):>9}  max_output={getattr(m, 'max_tokens', '?')}")
    except Exception as e:  # e.g., model not enabled in your org
        print(f"{model_id:<22} ✗ {type(e).__name__}")

# %% [markdown]
# ## 2. One call and its anatomy
# Pay attention to: `stop_reason`, the block types in `content` (with Opus 5.5, *thinking* is always on),
# and `usage`.

# %%
response = client.messages.create(
    model=MODELS["opus"],
    max_tokens=2000,
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": "In 2 sentences: what is a 'binding constraint' in architecture design?"}],
)
print([b.type for b in response.content])
print(text_of(response))
show_usage(response)

# %% [markdown]
# ## 3. Exercise: same prompt, three tiers
# **TODO:** run the same prompt with `haiku`, `sonnet`, and `opus` and fill in a mental table:
# perceived quality vs. cost vs. latency. Which workload would you choose each one for? (D2.1)

# %%
import time

prompt = "Classify this ticket into {billing, technical, sales} and justify it in 1 line: 'I was charged twice for my October subscription.'"
for tier in ("haiku", "sonnet", "opus"):
    t0 = time.time()
    r = client.messages.create(model=MODELS[tier], max_tokens=1000, output_config={"effort": "low"},
                               messages=[{"role": "user", "content": prompt}])
    print(f"\n[{tier}] {time.time() - t0:.1f}s → {text_of(r).strip()}")
    show_usage(r)

# %% [markdown]
# **Reflection (write it down):** for such a simple task, what would justify paying for Opus? Exam hint:
# choose the tier that meets *all* the binding constraints, not the "best" one.
