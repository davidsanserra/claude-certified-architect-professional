---
name: today
description: Daily study briefing for the CCAR-P learner. Shows days left, today's plan and progress, what's due, and runs today's session step by step (lesson digest, quiz, Feynman). Use when the learner says "today", "what's next", "let's study", or opens a session with a profile already set.
---

# Today's study session

All your replies to the learner go in the `language` from `my/profile.json`. Exam terms stay in English, with a translation in parentheses the first time each appears.

## 1. Status (5 lines max)
- Run `python tools/quiz.py brief` and `python tools/quiz.py stats`.
- Show: days left, the guide in force, today's focus domains and estimated minutes, and progress so far today (questions answered, reviews due). Add the weakest 2 objectives from `stats`.
- If the plan's feasibility is `not_feasible` and the exam is still 3+ days away, say it in one line and offer `/study-setup` to rebalance.
- **The learner kept the date against the advice** (`plan_mode: keep_date` in the profile): the brief gives a pace check.
  - `on_track`: one encouraging line.
  - `slipping`: one line on what to add today.
  - `behind`: be direct. At this pace they won't cover the plan. Offer the decision again: move the exam (earliest date from the brief), raise the hours, or keep going with triage. Once they answer, respect it and don't repeat it until the next day.
  - The same applies when the brief reports a failed checkpoint gate (mock under 65%).
- Mark completed tasks with `[x]` in `my/PLAN.md`.

- Offer the Study Studio for the day's practice: run `python tools/build_studio.py` first so it shows today's answers, then the `studio` launch config (desktop app) or `python tools/studio.py` (terminal). Or keep going here in chat; both record to the same progress.
- If `my/app/artifact.json` exists, the learner has their own private app. After a chat session with new answers, offer to refresh it with the `my-app` skill. To see what they did in the app, read its saved state as that skill describes.

## 2. Run the day, in this order (ask before each block; the learner can skip)
1. **Due reviews first.** `python tools/quiz.py next --due -n 10`, then run them as in the `quiz` skill.
2. **Lesson digest** for each focus domain. Read `modules/<module>/README.md` and give a tight digest in the study language. Cover the 3–5 decision rules from its decision tables and the common distractors. Name the case study, but don't paste the README. Offer to go deeper on any objective.
3. **New questions** on the focus domains, using the `quiz` skill. Aim for today's `new_questions` count from the plan; stop earlier if the learner wants.
4. **Flashcards.** Pick today's count from `flashcards/cards.json`, from the focus domains. Show the front, let the learner answer, then show the back. Keep a tally of the ones they missed and write it to `my/cards-missed.md`, so you can repeat them tomorrow. The Study Studio does proper spaced repetition if they prefer it.
5. **Feynman.** For 2 objectives from the focus domains, ask the learner to explain the decision and its trade-off in their own words. Grade it 0–5 against `docs/exam-blueprint.md` and the cards for that objective. Then give what's missing and a tighter 3–4 sentence version.
6. **Eve of the exam** (plan day kind `eve`): run a full mock instead. Use `python tools/quiz.py mock --guide <guide>` in their terminal, or the Study Studio Mock tab. Afterwards, review every miss with them.
7. **Exam day:** only a 10-minute recap of the Rules & traps (trap taxonomy in `docs/conventions.md` and the exam patterns in `docs/exam-blueprint.md`), plus exam technique from `docs/study-plan.md`. No new material.

## 3. Close
In 3 lines: what they did today, the one rule to remember, and tomorrow's focus. Update `my/PLAN.md`.
