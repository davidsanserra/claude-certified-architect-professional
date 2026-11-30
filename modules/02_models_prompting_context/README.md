# Module 02 — Claude Models, Prompting, and Context Engineering (13%)

> ~8 scored items out of 60. This is the "back-of-the-envelope" domain: many questions are solved with a single multiplication (tokens × price × volume) and by knowing **what invalidates the cache**. Prices and model behaviors were verified against the local API reference (Nov 2026); confirm them on the pricing page before using them outside the exam.

## 1. Blueprint objectives covered

| ID | Objective (verbatim, as it appears on the exam) |
|---|---|
| D2.1 | Model Tier Selection |
| D2.2 | System Prompt Diagnosis and Revision |
| D2.3 | Prompting Technique Selection |
| D2.4 | Context Composition and Token Economics |
| D2.5 | Cache Breakpoints and Reusable Packaging |
| D2.6 | Reasoning Effort and Context Lifecycle |

## 2. Mind map

- **D2.1** decides *which model* (intelligence ceiling, price, latency). **D2.6** decides *how much that model thinks* (`effort`) and how its context survives long sessions.
- **D2.2 / D2.3** decide *what you tell it* and *how*: first fix the specification (scope, format, audience, edge cases, uncertainty), then pick the minimal technique that corrects the observed failure.
- **D2.4 / D2.5** decide *how much it costs to tell it*: context composition, prefix caching, the `tools → system → messages` order, breakpoints, and packaging (Skills) so that stable content goes first.
- Cost-lever order the exam rewards: **caching and context hygiene (free) → effort → model (last)**. Switching models to save money when the cache is broken is a classic distractor.
- Cross-cutting rule: the observed failure dictates the lever. Broken format → structured output; fuzzy category boundary → few-shot; insufficient reasoning → effort; high cost with a repeated prefix → caching.

## 3. Key concepts

### D2.1 — Model Tier Selection

**Core idea.** Choose the **cheapest tier that meets *all* binding constraints** (minimum quality measured on *your* eval, latency, cost/volume, features, data residency). Also justify **why each alternative fails**: that is exactly what the exam options test.

| Model (ID) | Input / Output USD per MTok | Cache read | Default effort | When it wins |
|---|---|---|---|---|
| Claude Fable 5.2 (`claude-fable-5-2`) | 8 / 40 | 0.20 (0.025×) | `high` (thinking always on) | Very demanding reasoning and long-horizon agents **when Opus at high effort still falls short** of the quality floor. Requires 30-day retention (not suitable for ZDR orgs) |
| Claude Opus 5.5 (`claude-opus-5-5`) | 4 / 20 | 0.20 (0.05×) | `medium` (thinking cannot be disabled) | Recommended default: agentic coding, knowledge work, analysis. Starting point before moving up or down |
| Claude Sonnet 5.5 (`claude-sonnet-5-5`) | 2 / 10 | 0.10 (0.05×) | `high` | High-volume production with near-Opus quality; agents with many tools |
| Claude Haiku 5.5 (`claude-haiku-5-5`) | 0.10 / 0.50 (prompt ≤ 100K tok); 0.50 / 2.50 above that | ~0.1× (⚠️ Verify in the docs) | `medium` | Classification, routing, extraction, cheap subagents; tasks with **verifiable** output and critical latency |

All of them: 1M context, 128K max output, no `temperature`/`top_p`, no *prefill*; forced `tool_choice` returns a 400 on Opus/Sonnet 5.5.

**"Why each alternative fails" method** (use it on every tier question):
1. Compute the cost/day of each candidate with the scenario's tokens.
2. Eliminate those that exceed the cost or latency ceiling.
3. Of the remaining ones, eliminate those that don't reach the **measured** quality (not the "expected" quality).
4. Choose the cheapest one left. If none passes, the answer is to relax a constraint (or change the architecture), not to "pick the best one."

| Situation | Option | Why |
|---|---|---|
| 2M classifications/day, verifiable output, Haiku eval ≥ threshold | Haiku 5.5 at `low` | Meets quality; any higher tier multiplies cost 20-40× with no measurable benefit |
| Opus 5.5 at `xhigh` misses the threshold on the hard tail; latency is not binding | Fable 5.2 (via Batch if asynchronous) | The docs recommend starting with Opus and moving up to Fable when the eval at high effort falls short |
| Opus quality required but cost is high with a repeated prompt | Opus + caching (don't drop a tier) | Caching is a "free" lever; dropping a model tier changes the quality ceiling |
| Orchestrator delegating large volumes of independent work | Opus/Fable orchestrates, Haiku/Sonnet as workers | Only pays off when there is "volume to delegate"; in dependent chains, a single model at lower effort usually wins |

**Common distractors**
- "Use the most capable model to guarantee quality" when a lower tier already passes the eval and there is a cost ceiling.
- Comparing price *per token* instead of **cost per completed task** (an expensive model that finishes in fewer turns can end up cheaper).
- Switching models **within** a conversation to save money: the cache is per model (cold miss), and thinking blocks may not be readable by the other model.
- Forgetting Haiku 5.5's price jump above 100K prompt tokens.

### D2.2 — System Prompt Diagnosis and Revision

**Core idea.** Inconsistent outputs almost always come from **underspecification**, not from "lack of emphasis." Diagnose which dimension is missing and revise only that one, explaining the intent.

| Underspecified dimension | Symptom in the logs | Revision |
|---|---|---|
| **Scope** | Answers about topics/countries/products outside its domain | State what it covers and what it doesn't, and what to do with out-of-scope requests (route them) |
| **Format** | Sometimes a list, sometimes an essay; JSON occasionally broken | Specify the exact shape + an example; if it is machine-to-machine, use structured output |
| **Audience** | Technical jargon for end customers, or obvious explanations for experts | Say who the reader is and their level |
| **Edge cases** | Fails on tickets with two problems, mixed languages, empty attachments | List the real edge cases and the rule for each one |
| **Uncertainty / refusal** | Invents data when information is missing, or refuses legitimate cases | "If the data is not in the context, say so and route to X"; define what it *can* do |

**Over-constraint anti-patterns** (also tested):
- ALL CAPS and cascades of "NEVER/ALWAYS": current models follow instructions literally; absolute prohibitions cause **refusals of legitimate cases** ("don't talk about salaries" blocks "when is payroll paid?").
- Rules without the *why*: the model cannot generalize to the unforeseen case. Explain the intent ("don't reveal *other people's* salaries because that is personal data").
- Instructions inherited from older models ("don't be lazy," "use tools only when strictly necessary"): on Sonnet 5.5 they make it avoid tools it should use. Re-audit prompts when migrating.
- Asking it to "think less" in the prompt: with adaptive thinking this is controlled with `effort`, not with text.
- Asking the model to dump its internal reasoning into the response so you can "see it": this can trigger `reasoning_extraction` refusals; use `thinking.display: "summarized"`.

**Common distractors**
- Moving up a model tier or raising effort to fix a specification problem.
- Adding 50 examples when a single scope sentence is missing.
- Moving rules from the system prompt into the user turn (they lose operator authority and can be spoofed).

### D2.3 — Prompting Technique Selection

**Core idea.** Choose the technique that targets **the observed failure** at the lowest token cost.

| Observed failure | Technique | Why / cost |
|---|---|---|
| Clear task, the model gets almost everything right | **Zero-shot** with a good specification | Minimal cost; don't add anything |
| Category boundaries defined by internal convention (house style, subtle labels) | **Few-shot** with *contrastive* examples near the boundary | Conveys what the description cannot; the examples go in the cacheable prefix |
| Multi-step reasoning errors (calculation, logic, planning) | **Native adaptive thinking + `effort`** | On Opus 5.5 / Sonnet 5.5 / Haiku 5.5 thinking is native; raising effort is more reliable than "think step by step" in the text |
| Model without thinking available, or a route that must run without thinking | Prompted reasoning (ask for steps in tags before the answer) | Historical alternative; on current models it is usually worse than effort and spends visible tokens |
| Unparseable JSON, fields with varying names, out-of-range enums | **Structured output**: `output_config={"format": {"type": "json_schema", ...}}` or `client.messages.parse(output_format=Model)`; for tools, `strict: True` | Guaranteed by construction; neither few-shot nor effort provides that |

API notes the exam may use as a trap: there is no *prefill* (you cannot "start" the response with `{`); there is no `temperature`; `budget_tokens` returns a 400 on Opus 5.5 and Haiku 5.5; `thinking={"type": "disabled"}` returns a 400 on Opus 5.5.

**Common distractors**
- "Ask the model to think step by step" to fix broken JSON.
- Raising effort to resolve label ambiguity (spends tokens and barely moves the metric).
- Few-shot to guarantee format: it reduces errors, it doesn't eliminate them.

### D2.4 — Context Composition and Token Economics

**Core idea.** Cost/call = `uncached_input × p_in + cache_write × p_in × 1.25 + cache_read × p_read + output × p_out`. Multiply by volume. Trim what **does not contribute measured relevant information** (not what "looks big").

**Facts you need to know:**
- Cache write: **1.25×** input (5-min TTL) or **2×** (1-hour TTL). Read: **~0.1×** generic; **0.05×** on Opus 5.5 and Sonnet 5.5; **0.025×** on Fable 5.2.
- Minimum cacheable prefix on 5.x models: **512 tokens** (⚠️ Verify in the docs). Below that, the marker doesn't error: you simply get `cache_creation_input_tokens: 0`.
- Render order: **`tools` → `system` → `messages`**. The cache is a *prefix match*: one different byte at position N invalidates everything after it.
- `input_tokens` is only the uncached remainder. Actual prompt size = `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`.
- Break-even with a 5-min TTL: 2 requests (1.25 + 0.1 = 1.35 < 2). With a 1-hour TTL: 3 requests.

**Worked arithmetic (Sonnet 5.5, support assistant).** Stable prefix (tools + system) = 20,000 tokens; question = 500; output = 300; 50,000 calls/day; continuous traffic (the 5-min cache stays warm; ~1 write every 5 min = 288/day).

| Item | No cache | With cache |
|---|---|---|
| Prefix | 20,000 × 50,000 = 1,000 MTok × $2 = **$2,000** | read: 1,000 MTok × $0.10 = **$100** + write: 288 × 20,000 = 5.76 MTok × $2.50 = **$14.40** |
| Question | 25 MTok × $2 = $50 | $50 |
| Output | 15 MTok × $10 = $150 | $150 |
| **Total/day** | **$2,200** | **≈ $314** (−86%) |

Notice: with caching, output becomes almost half of the cost. The next lever is no longer input but output format/length or effort.

**Where to trim without losing information:**

| Situation | Trim | Condition |
|---|---|---|
| Top-20 retrieved chunks but recall@8 ≈ recall@20 | Drop to top-8 (or rerank) | The retrieval metric says so, not intuition |
| Huge manual in every prompt, each call uses one section | Put it behind a tool or Skill | If almost every call uses almost all of it, leave it in the cached prefix |
| Many tool schemas (> ~10K tokens) and few are used | Tool search with `defer_loading` | Below ~10K, the search step is overhead |
| Tool summaries in the system prompt | Remove them | The schemas are already rendered |
| Unbounded user input | `count_tokens` as an ingestion gate | Count first, then truncate/summarize/route to the Files API |

**Common distractors**
- Truncating history or documents "because they're big" without evidence that they don't contribute.
- Dropping a model tier when `cache_read_input_tokens` is 0 (fix the invalidator first).
- Computing with the full input price for tokens read from cache (or vice versa).

### D2.5 — Cache Breakpoints and Reusable Packaging

**Core idea.** Order by stability: **never changes → changes per session/tenant → changes per turn → changes per request**. Place breakpoints at the stability boundaries.

- Maximum of **4** `cache_control` breakpoints per request. The automatic one (top-level `cache_control={"type": "ephemeral"}`) uses one of them.
- Robust pattern for agents: **one explicit breakpoint at the end of the static prefix** (tools + system) + **automatic caching** for the conversation tail.
- Shared prefix + variable suffix: put the breakpoint at the end of the *shared* part, not of the whole prompt (otherwise every request writes an entry that nobody reads).
- Different TTLs: 1-hour entries must come **before** 5-minute entries.

**Silent invalidators** (look for them in any code artifact):

| Pattern | Effect |
|---|---|
| `datetime.now()` / date in the system prompt | A different prefix on every request |
| `uuid4()` / request ID at the start | Same |
| `json.dumps()` without `sort_keys=True`, iterating over a `set` | Non-deterministic serialization |
| User name/ID interpolated into the system prompt | A per-user prefix, with no reuse across users |
| Conditional sections (`if flag: system += ...`) | One entry per flag combination |
| Tool set built per user / reordered | Tools render at position 0: invalidates everything |
| Switching models, or top-level `effort`/`thinking` between requests | Cache is per model; effort/thinking invalidate at least the message cache |

Escape hatches that preserve the cache (5.x models): send a new mid-session instruction as a `{"role": "system", ...}` message inside `messages` instead of editing `system`; per-message effort changes (beta); `tool_addition`/`tool_removal` instead of editing `tools` (beta).

**Modular packaging / Skills.** A Skill is a folder with a `SKILL.md`: only its *description* is in context; the body loads when the task requires it. Use them for task-specific instructions you don't need on every call: they keep the prefix small and **stable**, and they are reused across agents/teams with governance (versioning, review). Trade-off: the model may need an extra turn to load it; validate with the eval.

**Common distractors**
- "Put `cache_control` on every block": more than 4 returns a 400 and doesn't fix the ordering.
- Moving to a 1-hour TTL when the problem is a timestamp in the system prompt.
- Putting variable content (tenant, date) first "so the model sees it first."

### D2.6 — Reasoning Effort and Context Lifecycle

**Effort** (`output_config={"effort": ...}`: `low` | `medium` | `high` | `xhigh` | `max`). It is the main lever for how much the model thinks, how many tool calls it makes, and how long it takes.

| Model | Default | Notes |
|---|---|---|
| Opus 5.5 | `medium` | Thinking always on; according to Anthropic, `medium` on 5.5 beats Opus 5 at `high` on coding/knowledge work. Set effort explicitly |
| Sonnet 5.5 | `high` | Recalibrated levels: `low` for chat/classification/extraction, `medium` for agentic coding |
| Haiku 5.5 | `medium` | `low` for high volume; at `low` on long agent prompts it may stop early |
| Fable 5.2 | `high` | — |

Rules: for less thinking, **lower effort** (don't ask for it in text). Run an effort sweep **before** switching models. Use the "re-run failures at high effort" pattern when you have a verifier. Changing top-level effort mid-session invalidates the cache; use the per-message change (beta) if you need to vary it.

**Context lifecycle in long-running agents:**

| Mechanism | What it does | When | Watch out |
|---|---|---|---|
| **Context editing** (`clear_tool_uses_20250919`, `clear_thinking_20251015`; beta `context-management-2025-06-27`) | **Deletes** old tool results / thinking based on thresholds | Bulky results that only matter in the step where they are read (logs, searches) | Each pass rewrites the cached conversation: it is a *window* tool, not a savings tool. Use a high threshold and batch deletions (`clear_at_least`) |
| **Compaction** (`compact_20260112`; beta `compact-2026-01-12`) | **Summarizes** older context server-side into a `compaction` block | The session is about to approach the context limit | Return the full `response.content` (the compaction block must be preserved) |
| **Memory tool** (`memory_20250818`) | The model reads/writes files in `/memories`; you implement the storage | State that must **persist across sessions** | Does not free up the current session's window on its own |

Editing and compaction are **intra-session**; memory is **inter-session**. Many long-running agents combine all three.

**Common distractors**
- Using the memory tool to fix a context overflow within a single session.
- Saving "lessons learned" by editing the system prompt every session (invalidates the cache and doesn't scale).
- Effort `max` on every step of an agent with a latency requirement.

## 4. Case study — An insurer's "Policy Assistant"

**Context.** An insurer runs an internal assistant on Sonnet 5.5; 40,000 queries/day from call-center agents; p95 SLA of 6 s; ceiling of $1,000/day. Current bill: ≈ $2,660/day. The team proposes "dropping to Haiku."

**Artifact (log of 3 consecutive requests):**

```text
req_1  input_tokens=31240  cache_creation_input_tokens=0  cache_read_input_tokens=0  output_tokens=410
req_2  input_tokens=31262  cache_creation_input_tokens=0  cache_read_input_tokens=0  output_tokens=388
req_3  input_tokens=31251  cache_creation_input_tokens=0  cache_read_input_tokens=0  output_tokens=402

system[0] = f"You are the policy assistant. Agent: {agent_name}. Time: {datetime.now()}\n" + POLICY_MANUAL   # ~24,000 tok
tools     = build_tools(user.permissions)   # 6 tools, ordered by a set() of permissions  (~6,000 tok)
cache_control: none
```

**Worked resolution.**
1. `cache_read_input_tokens = 0` every time and there is no marker → there is no caching. There are also three invalidators: `agent_name`, `datetime.now()` at the start of the system prompt, and tools built from a `set` (non-deterministic order).
2. Fix: tools sorted by name and the same set for every agent in the role; `POLICY_MANUAL` as a stable system block with `cache_control`; the agent name and time as text in the user turn (or a `role: "system"` message after the history).
3. Arithmetic: prefix ~30,000 tok × 40,000 = 1,200 MTok/day. Without caching: $2,400; with reads at $0.10/MTok: $120 (+ writes ~288 × 30,000 × $2.50/MTok ≈ $22). Uncacheable remainder ≈ 1,250 tok × 40,000 = 50 MTok × $2 = $100. Output ≈ 400 × 40,000 = 16 MTok × $10 = $160. Total ≈ $400/day (previously ≈ $2,660): **meets the ceiling without changing models**.
4. Why not Haiku: it changes the quality ceiling with no eval to back it up and doesn't fix the defect; once caching is fixed, additional savings are no longer the binding constraint.

## 5. Self-assessment

1. Explain why a task with verifiable output and 2M calls/day almost never justifies Opus even though it "is better."
2. Explain why `cache_read_input_tokens = 0` should be investigated before proposing a tier change.
3. Explain the difference between context editing, compaction, and the memory tool, and give a case where all three coexist.
4. Explain why "NEVER talk about X" can increase the rate of legitimate refusals and how you would rewrite it.
5. Explain when few-shot is better than raising `effort`, and when the reverse is true.

## 6. Resources

- Models and pricing: https://platform.claude.com/docs/en/about-claude/models/overview · https://platform.claude.com/docs/en/about-claude/pricing
- Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Effort: https://platform.claude.com/docs/en/build-with-claude/effort
- Context editing: https://platform.claude.com/docs/en/build-with-claude/context-editing
- Compaction: https://platform.claude.com/docs/en/build-with-claude/compaction
- Memory tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- Token counting: https://platform.claude.com/docs/en/build-with-claude/token-counting
- Structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- Agent Skills: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Prompt engineering overview: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview
- Skilljar (Anthropic Academy, *Claude Architect* path): *Building with the Claude API* (prompting, caching, and tool use sections); *Introduction to Agent Skills* (verify the exact course name in the path).
