---
name: study-setup
description: Onboard a learner to this CCAR-P study kit. Asks study language, exam date and daily hours, runs a short diagnostic test, checks whether the date is realistic (and proposes more hours, a later date or a triage plan if not), then builds their personal workspace in my/ (profile, plan, glossary). Use on the first session (no my/profile.json), or when the learner wants to change date, language or pace, or retake the diagnostic.
---

# Study setup: diagnose, check feasibility, plan

Goal: in about 20–30 minutes, turn this generic kit into a plan the learner can actually complete. Everything personal goes in `my/` (git-ignored). Never edit the shared materials (`modules/`, `question_bank/`, `flashcards/`, `docs/`) for one learner.

## 1. Check what exists
If `my/profile.json` exists, read it and show the current settings in one line. Ask whether to keep them, change them, or retake the diagnostic. If they keep everything, jump to step 6 and show today's tasks.

## 2. Ask three questions (one AskUserQuestion call)
1. **Study language**: the language you will coach and explain in. Options: English, Español, Other. Add one line: the exam is in English, so the materials and exam terms stay in English, and you explain in their language.
2. **Exam date**: options for the next two Saturdays, plus Other (they type a date). Convert what they type to `YYYY-MM-DD` and confirm it if it's ambiguous. They may not have booked yet. That's fine: treat it as a target date.
3. **Hours per day**: 1 h / 2 h / 3 h / 4 h+.

Write `my/profile.json`:
```json
{"language": "es", "exam_date": "2026-12-05", "hours_per_day": 2, "created": "<today>"}
```

## 3. Diagnostic test (baseline)
Offer **Full (14 questions, about 25 min)** or **Quick (7 questions, about 12 min)**. Recommend Full unless the exam is within 2 days.
- Get the IDs with `python tools/make_plan.py --pick-diagnostic`. These are 2 per domain, in order D1…D7. For Quick, take the first ID of each domain.
- Load the questions from `question_bank/d<N>.json`. Show them **one at a time**, in English, exactly as written: the scenario, the question, the lettered options, and "Select N" when `select` > 1. The learner replies with letters.
- **No feedback during the test**, as in the real exam. Don't reveal answers and don't hint.
- Record each answer as soon as it is given: `python tools/quiz.py record <ID> <letters> --mode diagnostic`. That mode returns no feedback, so nothing leaks mid-test, and the answers feed the plan, the stats and the Study Studio.
- Prefer clicking to chatting? The Studio has the same test: Today → **Take the diagnostic**. Answers given there stay in the Studio; set the same date and hours there and it runs the same feasibility check.
- Show the result per domain (for example "D3 Integration: 1/2") and the overall score. Then debrief the misses briefly, in their language: the right answer, the clue in the scenario, and the trap tag (`traps` field, defined in `docs/conventions.md`). Two questions per domain is a coarse signal; say so in one line.
- If they skip the test, continue. The plan then assumes an average level in every domain.

## 4. Feasibility
Run `python tools/make_plan.py --exam <date> --hours <h> --json` and read `feasibility`:
- **feasible**: say so in one line, with required vs available hours, and continue.
- **tight**: say it is doable with no slack. Suggest adding 30 minutes on 1–2 days, or accepting the triage on the lightest domains.
- **not_feasible**: be direct, right after the diagnostic result. Say it plainly in their language, for example: "You're not ready for <date> yet (baseline X%), and at H h a day you won't get there in time: you need about R h and have A h." `feasibility.readiness` (ready / gaps / not_ready) tells you how hard to put the first half. Then offer the choice in one AskUserQuestion:
  1. **Move the exam (recommended)** to `options.move_exam.earliest_date` or later. If the move crosses 2026-12-07, the Dec 7 guide applies there (70 items, and D3 weighs 21% instead of 19%). Mention it in one line. Tell them to check the rescheduling rules in Partner Academy → Certifications. Don't state a policy you haven't seen. Context they should weigh: a failed attempt means waiting 14 days to retake, plus a new fee.
  2. **Keep the date and go all in**: about `options.more_hours.hours_per_day` h a day, every day until the exam. When `options.more_hours.effort` is `very_high`, say so in those words. This is a legitimate choice: respect it, don't argue. Tell them the plan re-checks the pace every day and they can still switch to option 1 at any point.
  3. **Keep the date and triage**: same hours, covering the domains as in `options.triage.covers`, highest weight and largest gap first. Be clear that the uncovered part is a risk on exam day.
  - If `feasibility.warning` is present (low baseline with under a week left), recommend option 1 explicitly and say why in one sentence. Option 2 stays available.
  - For option 2, write `"plan_mode": "keep_date"`, `"hours_before": <their original hours>`, and the new `hours_per_day` to the profile. For option 3, write `"plan_mode": "triage"`. The SessionStart brief then runs a daily pace check (on_track / slipping / behind) and offers the decision again when they fall behind, or when a checkpoint mock scores under 65%.
- Update `my/profile.json` with any new date or hours they choose, then rerun `make_plan.py` with those values.

## 5. Write the plan
Write `my/PLAN.md` **in the study language**:
- a header with exam date, days left and the guide note;
- the baseline per domain and the feasibility verdict, plus the choice they made;
- one section per day, with checkboxes, focus domains, estimated minutes and tasks.

Keep file paths, objective IDs (D3.8), exam terms (binding constraint, least privilege, prompt caching…), course names and tool names in English. Translate the rest. If some days are in `over_budget_days`, propose trims in this order: (1) skip Feynman on that day, (2) review-only flashcards for the two lowest-weight domains, (3) shorten the checkpoint mock. Never trim the full mock on the eve of the exam.

If the language is not English, also write `my/GLOSSARY.md`: about 40 key English exam terms from `docs/exam-blueprint.md`, the trap taxonomy and the module READMEs. Use a table: English term · translation · one-line meaning, English first, so they recognize the wording on exam day.

## 6. Open the Study Studio
The Studio is the main place to study: a friendly page with today's plan, spaced-repetition flashcards, interleaved sprints, timed mocks, a rules sheet and Feynman grading.
- Run `python tools/build_studio.py`. It copies `my/profile.json` and `progress/progress.json` into `studio/data/`, so the Studio opens with their date, hours and diagnostic already in.
- **Claude desktop app**: start the preview with launch config `studio` (`.claude/launch.json`). The page opens in the browser pane next to the chat.
- **Terminal / CLI**: tell them to run `python tools/studio.py`. It builds, serves on http://localhost:8765 and opens their browser.
- **Their own app**: if an Artifact tool is available, offer to make their private app with the `my-app` skill. It publishes the Studio to their Claude account with their date, hours and diagnostic loaded, keeps progress in sync between phone and laptop, and grades Feynman answers with Claude.

Other ways to study, in one line each:
- **Here, with you**: "quiz me on today's focus", "explain D3.8 in <language>", "review my mistakes". Everything goes through `quiz.py record`, so the Studio sees it after the next `build_studio.py`.
- **CLI**: `python tools/quiz.py practice --tutor`, `review`, `mock --guide <nov|dec7>`, `stats`.
- Re-run `/study-setup` whenever the date or pace changes, or to retake the diagnostic after a few days. It recalibrates the plan.

Finish with today's tasks as a short checklist in the study language.
