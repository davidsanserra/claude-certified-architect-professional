# Features for Better Learning

`anthropics/courses` is excellent for *learning the API*, but it is linear and measures nothing. A professional scenario-based exam rewards something else: **deciding well under constraints, quickly, and with well-calibrated confidence**. These features target exactly that.

## ✅ Included

| Feature | Where | Why it helps |
|---|---|---|
| Blueprint-weighted mock exam (Dec 7 or Nov guide), timed, no feedback until the end | `quiz.py mock` | Reproduces the real item distribution and time pressure |
| Adaptive practice (prioritizes unseen, missed, overdue questions) | `quiz.py practice` | Spends your time on what you don't know |
| Spaced repetition (Leitner 0/1/3/7/16 days) | `quiz.py review` | Long-term retention with 15 min/day |
| Confidence calibration (do you get right what you think you know?) | `quiz.py stats` | On the exam, overconfidence is the most expensive mistake |
| Socratic tutor with Claude when you miss a question (doesn't give the answer, makes you generalize) | `--tutor` | Turns every mistake into a transferable rule |
| Readiness index (accuracy × coverage × weight) | `quiz.py stats` | Avoids the false "I'm doing fine" from having seen only one domain |
| Labs as percent-format `.py` → notebooks | `build_notebooks.py` | Readable diffs, editable in an IDE, notebooks if you want them |
| Bank validator (schema, balanced letters, "the correct answer is the longest one") | `quiz.py validate` | Keeps you from learning tricks of the bank instead of the subject matter |
| Trap-type analysis: every distractor tagged with the pattern it exploits (`trust-the-model`, `symptom-not-mechanism`, `no-trade-off`, `detective-not-preventive`, `wrong-binding-constraint`, `over-engineering`, `excess-privilege`, `violates-hard-constraint`, `misdiagnosis` — see [conventions](conventions.md#trap-taxonomy)) | `traps` field in `question_bank/` · Study Studio | Shows **which trap you fall for**, which is more actionable than "you're missing D3" |
| Study Studio: interactive web app with spaced-repetition flashcards, interleaved sprints, timed mock exam, and progress dashboard | `tools/build_studio.py` | One place for the daily 25-minute sprint; interleaving domains builds the discrimination the exam demands |
| Decision-rule flashcards (`rule`, `contrast`, `trap`, `number`) | `flashcards/cards.json` | Compresses each objective into rules you can recall in seconds, reviewed by spaced repetition |

## 🧭 Proposals (ordered by impact / effort)

### 1. Generated artifact drills ⭐ (high impact, medium effort)
The exam hands you other people's artifacts. A `quiz.py drill -o D4.5` command asks Claude for an artifact (trace, `settings.json`, ADR, SLA) **with a planted flaw and a structured answer key**; you diagnose it in free text and a judge (another model, fixed rubric) scores it. Unlimited practice of exactly the exam's type.

### 2. Question generator with adversarial verification (high impact, medium effort)
A `generate → critique → (human) approve` pipeline: one model drafts questions per objective; a second model tries to defend each distractor as correct; only the questions that survive pass, marked `"status": "unreviewed"` until you review them. With the **Batches API** the cost drops by half. It is also a real D4.3 exercise (judge biases).

### 3. "ccar-coach" Claude Code plugin (medium impact, low effort — and it trains D7)
Package the repo as a plugin: `/quiz`, `/drill D3.8`, `/explain D1.6` commands, a Skill with the blueprint, and a hook that logs the session to your journal. You study from Claude Code **and** practice D7.1 (plugins, skills, hooks, marketplace) with your own case.

### 4. "Feynman" mode with a rubric (medium impact, low effort)
`quiz.py explain D5.4`: you write (or dictate) the explanation of an objective; Claude scores it against a rubric of the module's key points and tells you what was missing. Detects shallow understanding that multiple-choice questions don't catch.

### 5. Chained cases (medium impact, medium effort)
The same fictional company across 6–8 interdependent questions (you choose the surface in question 1 and that changes the answer to question 4). Trains you to keep constraints in your head, as in the exam's long scenarios.

### 6. Publishable progress dashboard (medium impact, low effort)
An HTML page generated from `progress.json`: heat map by objective, mock exam trend, calibration, most frequent traps, and average time per item. Useful if you study as a team (partners) or to show progress to your manager.

### 7. Per-item pacing (medium impact, low effort)
Record the time for each answer and flag domains where you take > 2.5 min: on the exam, time, not knowledge, is often the bottleneck in D1 and D4.

### 8. Change watcher for recertification (medium-term impact)
A scheduled task that reviews release notes and model/feature deprecations and opens a "what changed" issue with the impact on each objective. On-time renewal is *review what changed + assessment*: this prepares it automatically and keeps the repo alive.

### 9. Group study (variable impact)
Optional leaderboard among colleagues at the same partner, a shared bank with cross-review of questions, and case "duels." Cross-reviewing questions is itself D6.2 practice (reviewing other people's artifacts).

### 10. Export to Anki
Convert the objectives and the rules from your mistake journal into cards, for those who already use Anki.
