---
name: quiz
description: Quiz the CCAR-P learner in chat with exam-style scenario questions, record every answer in the practice engine, and coach with Socratic hints and trap analysis. Accepts a domain (e.g. "quiz D3"), an objective ("quiz D3.8"), "due", "weak", or a count ("quiz 10").
---

# Quiz in chat

Scoring and progress always go through `tools/quiz.py`, so the plan, stats and spaced repetition stay accurate. Never score an answer yourself, and never reveal an answer before the learner's attempt is recorded.

## Pick questions
- Domain or objective given: `python tools/quiz.py next -d 3 -n 5` or `python tools/quiz.py next -o D3.8 -n 5`.
- "due": `python tools/quiz.py next --due -n 10`.
- "weak" or nothing given: take today's focus domains from `python tools/quiz.py brief`, or else just `python tools/quiz.py next -n 5`. The engine already prioritizes unseen, missed and overdue items.

## For each question
1. `python tools/quiz.py show <ID>`. Present it **in English, exactly as written**: domain and objective in one line, the scenario (keep tables and configs as code blocks), the question, then the lettered options. If `select` > 1, say "Select N."
2. The learner answers with letters. Ask for confidence in one word: low / medium / high (1/2/3). If they skip that, record no confidence.
3. `python tools/quiz.py record <ID> <letters> --conf <1-3>`.
4. Coach **in the study language**:
   - **Correct:** confirm in one line and give the key reason from `rationale`. If confidence was low, add one sentence on how to recognize it next time.
   - **Wrong:** don't give the answer yet. Ask **one** Socratic question that points at the clue in the scenario (the binding constraint, the irreversible step, the data that changed…). Let them try once more, but don't record the second attempt. Then reveal: the right answer, the `rationale`, and for each wrong pick its explanation and **trap** (`wrong_picks[].trap` + `trap_definition`). End with a one-line rule starting "Rule:".
   - **Wrong with high confidence:** flag it as the most valuable kind of miss.
5. Keep the pace brisk. After every 5 questions, give a one-line tally and the trap that has caught them most often.

## Mock mode ("mock in chat")
Use `python tools/quiz.py next -n <N>`, with N 20 by default, and record each answer with `--mode mock`. Give **no feedback until the end**. Show a timer reminder at the start (1.7 min per item). At the end, run `python tools/quiz.py stats` and review the misses in the same way.

## Diagnostic mode
This mode is used by `study-setup`. Get the IDs from `python tools/quiz.py next --diagnostic` (add `--quick` for the short version). Record each answer with `--mode diagnostic`: that mode returns no feedback. Debrief only at the end.
