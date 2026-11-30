# Repository Conventions

Inspired by [anthropics/courses](https://github.com/anthropics/courses): short lessons + labs that run against the real API. Key difference: everything here is oriented toward the **CCAR-P blueprint** and the reasoning about artifacts (logs, configs, ADRs) that the exam requires.

## Language
- All content in US English. Technical terms, API names, parameters, and blueprint objective names are kept verbatim as they appear in the official exam guide.

## Module structure (`modules/NN_name/`)

```
README.md      # Lesson (see template below)
lab.py         # Lab in "percent" format (# %% cells). Converted to lab.ipynb with tools/build_notebooks.py
artifacts/     # (optional) sample logs, configs, ADRs, traces that the lab or the questions analyze
```

### `README.md` template
1. **Blueprint objectives covered** — list of IDs (`D3.1` …) with their official names.
2. **Mind map** — 5–8 lines: how the objectives fit together.
3. **Key concepts** — one `###` section per objective with: the core idea, a *decision table* (situation → option → why), and typical exam traps ("common distractors").
4. **Case study** — a company scenario with an artifact (config, log, diagram in text/mermaid) and the reasoned resolution.
5. **Self-assessment** — 5 open questions of the "explain why…" type.
6. **Resources** — official docs (docs.claude.com / platform.claude.com / code.claude.com / modelcontextprotocol.io) and relevant Skilljar courses from the *Claude Architect* path.

### `lab.py` conventions
- First markdown cell: lab objective, estimated cost (order of magnitude), and the blueprint objectives it practices.
- `from tools.claude_helpers import client, MODELS, show_usage` — never create clients with an API key in the code.
- Default model: `MODELS["opus"]` (`claude-opus-5-5`). Use `MODELS["haiku"]` / `MODELS["sonnet"]` **only** when the exercise is specifically about comparing tiers or about cost.
- Each exercise: markdown cell with the prompt → code cell with `# TODO` → cell with a commented or collapsible solution (`# --- SOLUTION ---`).
- Labs that don't need to call the API (artifact analysis) are also valid, and preferable when the objective is diagnostic.

#### API (Python `anthropic` SDK) — rules that avoid errors with current models
- Opus 5.5: thinking is always on; do **not** send `thinking={"type": "disabled"}` or `budget_tokens` (400). Control depth with `output_config={"effort": "low"|"medium"|"high"|"xhigh"|"max"}` (default `medium`).
- Do not use `temperature` / `top_p` / `top_k` (400 on the current API).
- There is no assistant *prefill*; for JSON use `client.messages.parse(..., output_format=PydanticModel)` or `output_config={"format": {...}}`.
- Forced `tool_choice` (`any`/`tool`) returns 400 on Opus 5.5 / Sonnet 5.5: use `auto` + `strict: True`.
- Caching: `cache_control={"type": "ephemeral"}` (automatic top-level) or on blocks; verify `usage.cache_read_input_tokens`.
- Iterate over `response.content` checking `block.type` before reading `.text`.

## Question bank (`question_bank/dN.json`)

A JSON list of objects:

```json
{
  "id": "D3-007",
  "domain": 3,
  "objective": "D3.8",
  "difficulty": 2,
  "scenario": "Company context with explicit constraints and, if applicable, an artifact (log, config, table) in text.",
  "question": "Which change resolves…?",
  "select": 1,
  "options": {"A": "…", "B": "…", "C": "…", "D": "…"},
  "answer": ["B"],
  "rationale": "Why the correct answer is correct (binding constraint, mechanism).",
  "distractors": {"A": "Why it fails", "C": "…", "D": "…"},
  "traps": {"A": "trust-the-model", "C": "symptom-not-mechanism", "D": "over-engineering"},
  "refs": ["https://docs.claude.com/..."],
  "tags": ["idempotency", "retries"]
}
```

`traps` (optional) maps **each wrong option letter** to exactly one tag from the [trap taxonomy](#trap-taxonomy). Correct letters never appear in `traps`. The practice tools use it to report *which kind of trap* you fall for, not just which domain you miss.

Quality rules (same as the real exam):
- **Original.** Never copy questions from the exam, the official guide, or third-party banks.
- Scenario with explicit constraints; all 4 options plausible and of similar length; the correct one must **not** always be the longest.
- `select` > 1 for multiple-response items (then 5 options and `answer` with `select` letters).
- `difficulty`: 1 = recall/apply, 2 = analyze, 3 = evaluate among options that are all defensible.
- Distribute the correct letter (A/B/C/D) evenly.

## Trap taxonomy

Each distractor exploits one reasoning error. Tag it with the one that best explains why a well-prepared candidate might still pick it:

| Tag | Definition |
|---|---|
| `trust-the-model` | Relies on prompt instructions or model behavior where a deterministic control is needed. |
| `symptom-not-mechanism` | Reduces the frequency or impact of a failure without removing its cause. |
| `no-trade-off` | Claims every constraint is satisfied at no cost. |
| `detective-not-preventive` | Logs, monitors, or reviews after the fact where prevention is required. |
| `wrong-binding-constraint` | Optimizes a constraint that isn't the binding one. |
| `over-engineering` | Uses a heavier pattern, model, or process than the constraints require. |
| `excess-privilege` | Keeps or grants access the task does not need. |
| `violates-hard-constraint` | Breaks an explicitly stated hard requirement (e.g., residency, budget, SLA). |
| `misdiagnosis` | Blames the wrong component for an observed failure. |

## Flashcards (`flashcards/cards.json`)

A JSON list of decision-rule flashcards, used by the Study Studio's spaced-repetition deck:

```json
{
  "id": "FC-D3.8-01",
  "domain": 3,
  "objective": "D3.8",
  "kind": "rule",
  "front": "…",
  "back": "…",
  "example": "Optional one-line scenario."
}
```

- `id`: `FC-<objective>-<NN>`, unique.
- `domain` / `objective`: same values as the question bank; `objective` must start with `D<domain>.`.
- `kind`: one of `rule` (a decision rule: "when X, choose Y because Z"), `contrast` (two similar options and what separates them), `trap` (a tempting wrong answer and why it fails), `number` (a figure worth memorizing, such as an exam fact or a limit).
- `front` / `back`: short — the front is the cue, the back is the answer you should be able to say out loud.
- `example` (optional): a single-line scenario that grounds the rule.
- Same originality rule as the question bank.
