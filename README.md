# Claude Certified Architect – Professional (CCAR-P) Study Kit

**Free, unofficial study guide and practice app for Anthropic's Claude Certified Architect – Professional exam (CCAR-P).** It includes 70 original scenario-based practice questions, 140 decision-rule flashcards, timed mock exams, hands-on labs against the Claude API, and an adaptive study plan built from your exam date.

[![Open the Study Studio](https://img.shields.io/badge/Study%20Studio-open%20the%20app-c2410c?style=for-the-badge)](https://davidsanserra.github.io/claude-certified-architect-professional/)

[![License: CC BY-NC-ND 4.0](https://img.shields.io/badge/license-CC%20BY--NC--ND%204.0-lightgrey)](LICENSE)
![Works offline](https://img.shields.io/badge/app-installable%20%C2%B7%20works%20offline-2f7d4f)
![Unofficial](https://img.shields.io/badge/unofficial-not%20affiliated%20with%20Anthropic-6a645a)

> **Unofficial.** Not affiliated with or endorsed by Anthropic. It contains **no real exam questions**: every question is original. The authoritative reference is the *Exam Guide* on Anthropic Partner Academy.

## Start studying in one minute

- **In your browser or on your phone:** open the **[Study Studio](https://davidsanserra.github.io/claude-certified-architect-professional/)**. Set your exam date, take the 14-question diagnostic, and follow the daily plan. Install it (*Install app*, or Safari → Share → *Add to Home Screen*) and it works offline.
- **With Claude Code as your coach:** download or clone this repo, open it in Claude Code and say hi. Claude asks your language, exam date and hours, runs the diagnostic, tells you whether your date is realistic, and coaches you every day. Ask for **"make my app"** and it publishes your own private Study Studio to your Claude account, with your plan and progress already in it.

```bash
git clone https://github.com/davidsanserra/claude-certified-architect-professional.git
```

## What's inside

| | |
|---|---|
| **Study Studio** | Installable web app: adaptive day-by-day plan, spaced repetition (SM-2), 25-minute interleaved sprints, scenario drills with confidence rating, timed weighted mock exams, a rules cheat sheet |
| **70 practice questions** | Original exam-style scenarios across all 7 domains. Every wrong option is tagged with the reasoning trap it represents |
| **140 flashcards** | Decision rules, contrasts, traps and numbers, mapped to the 39 exam objectives |
| **7 domain modules** | A lesson with decision tables, a runnable lab against the Claude API, and artifacts to diagnose (logs, configs, ADRs, SLAs) |
| **Feasibility check** | A diagnostic estimates your level and tells you honestly whether your exam date is realistic, with options if it isn't |
| **Claude Code skills** | `study-setup`, `today` and `quiz`: Claude coaches you in your own language while the materials stay in English, like the exam |

The method follows what learning research supports: active recall, spaced repetition, interleaving, timed practice, confidence calibration and explaining concepts back (Feynman).

## The exam in 30 seconds (guide v1.1, effective Dec 7, 2026)
70 items (60 scored) · 120 min · passing score 720/1000 · USD 175 · valid for 12 months.

| Domain | Weight | Module |
|---|---|---|
| 1 · Solution Design and Architecture | 18% | [01_solution_design](modules/01_solution_design/) |
| 2 · Claude Models, Prompting, and Context Engineering | 13% | [02_models_prompting_context](modules/02_models_prompting_context/) |
| 3 · Integration | **21%** | [03_integration](modules/03_integration/) |
| 4 · Evaluation, Testing, and Optimization | 17% | [04_evaluation_testing](modules/04_evaluation_testing/) |
| 5 · Governance, Safety, and Risk Management | 16% | [05_governance_safety](modules/05_governance_safety/) |
| 6 · Stakeholder Communication and Lifecycle Management | 7% | [06_stakeholder_lifecycle](modules/06_stakeholder_lifecycle/) |
| 7 · Developer Productivity and Operational Enablement | 8% | [07_devprod_enablement](modules/07_devprod_enablement/) |

Objective details, checklist, and differences from the November guide: **[docs/exam-blueprint.md](docs/exam-blueprint.md)**.

## Getting started in Claude Code (recommended)

Open the repo in Claude Code and say hi. On the first session Claude runs the `study-setup` skill:

1. It asks your **study language**, your **exam date** and how many **hours a day** you have.
2. It runs a short **diagnostic test**: 14 questions, 2 per domain, with no feedback until the end. From the results it estimates the hours you need and compares them with the hours you have. If the date isn't realistic, it says so and offers three ways out: move the exam (with the earliest sensible date), study more hours a day, or follow a triage plan that covers the highest-value domains first.
3. It builds your personal workspace in `my/` (git-ignored): `profile.json`, a day-by-day `PLAN.md` in your language, and a glossary of the English exam terms if you study in another language.
3. Every later session opens with today's tasks and days left. Claude coaches in your language (quizzing, Socratic hints, Feynman grading), while the materials stay in English like the exam.

Change your date or pace any time with `/study-setup`. The plan comes from `python tools/make_plan.py --exam YYYY-MM-DD`, which uses the same algorithm as the Study Studio. If the exam is before Dec 7, 2026, it switches to the November guide weights automatically.

## Getting started (manual)

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env
```

Then follow [modules/00_setup](modules/00_setup/) (baseline diagnostic) and the **[study plan](docs/study-plan.md)** (6 weeks or a 14-day intensive, with the Skilljar courses mapped to each domain).

## Practice

```powershell
python tools/quiz.py practice -d 3 --tutor
```
```powershell
python tools/quiz.py review
```
```powershell
python tools/quiz.py mock
```
```powershell
python tools/quiz.py stats
```

| Command | What it does |
|---|---|
| `practice [-d N] [-o D3.8] [-n 10] [--tutor]` | Adaptive practice: unseen, missed, or overdue questions first. `--tutor` opens a Socratic tutor with Claude when you miss one |
| `review` | Spaced repetition (Leitner) of what is due today |
| `mock [--guide dec7\|nov] [-n 60]` | Timed mock exam, items distributed by blueprint weights, per-domain report and estimated scaled score |
| `stats` | Accuracy by domain and objective, readiness index, confidence calibration, weakest objectives, trap profile (which reasoning errors catch you) |
| `validate` | Checks the question bank and flashcards (schema, trap tags, and biases such as "the correct answer is the longest one") |

## Study Studio

**Open it: [davidsanserra.github.io/claude-certified-architect-professional](https://davidsanserra.github.io/claude-certified-architect-professional/)**

The Study Studio is an interactive web app. Set your exam date and it builds an adaptive day-by-day plan. It combines spaced-repetition flashcards, 25-minute interleaved sprints, scenario drills with confidence rating and trap analysis, a timed weighted mock exam, and a progress dashboard. It is built from `question_bank/` and `flashcards/` by running `python tools/build_studio.py`.

**Phone, desktop and offline.** The Studio is an installable web app (PWA). Open it once while online, then install it: on Android or desktop Chrome/Edge use *Install app*, and on iPhone use Safari → Share → *Add to Home Screen*. After that it works with no connection, for example on the metro. Progress is saved on each device; use **Settings → Export / Import** to move it between your phone and your laptop. Import merges the two, so nothing is lost. Run it locally with `python tools/studio.py`. The public copy is served from GitHub Pages, so it installs on any phone.

**Your own private app (with Claude Code).** Open the repo in Claude Code (desktop app or claude.ai/code) and say **"make my app"**. Claude builds the Studio with your exam date, daily hours and answers loaded and publishes it as a private artifact on your Claude account: only you can open it. Progress is saved to your account, so your phone and your laptop show the same thing, and Claude grades your Feynman explanations inside the app. Say "update my app" after studying in chat and it adds those answers. It needs a connection; for study with no signal, use the installed public Studio and move progress with Export / Import.

## Structure

```
docs/
  exam-blueprint.md     objectives D1.1–D7.3 + checklist + exam patterns
  study-plan.md         6-week / 14-day plan + Skilljar courses by domain
  features-roadmap.md   included and proposed learning features
  conventions.md        how to write lessons, labs, questions, and flashcards
modules/
  00_setup/             environment + baseline diagnostic
  01…07/                README (lesson) · lab.py (→ lab.ipynb) · artifacts/
  capstone/             end-to-end project covering all 7 domains
question_bank/          d1.json … d7.json (original scenario questions)
flashcards/             cards.json (decision-rule flashcards)
tools/
  quiz.py               practice engine
  claude_helpers.py     client, models, cost, and usage
  build_notebooks.py    lab.py → lab.ipynb
  build_studio.py       question_bank/ + flashcards/ → Study Studio web app (--app: your private app in my/app/)
  make_plan.py          exam date → day-by-day plan (used by /study-setup)
  studio.py             build + serve the Study Studio locally
studio/                 Study Studio web app (index.html + data/, installable and offline: manifest + sw.js)
.claude/skills/         study-setup, today, quiz, my-app: coaching skills for Claude Code
CLAUDE.md               how Claude coaches you in this repo
my/                     your personal plan, profile, notes (git-ignored)
```

## Labs and models
The labs use the official `anthropic` SDK with `claude-opus-5-5` by default (Sonnet 5.5 / Haiku 5.5 only when the exercise compares tiers or cost). Each lab states its estimated cost. Run them cell by cell in VS Code/Cursor, or generate notebooks with `python tools/build_notebooks.py`.

## FAQ

**What is the CCAR-P exam?** The Claude Certified Architect – Professional certification from Anthropic. It tests architectural decisions for production systems built on Claude: solution design, models and prompting, integration (tools, MCP, RAG), evaluation, governance and safety, stakeholder communication, and developer productivity. Details are in [docs/exam-blueprint.md](docs/exam-blueprint.md).

**How long does it take to prepare?** It depends on your starting level. Take the diagnostic in the Study Studio: it estimates the hours you need and compares them with the hours you have before your exam date. The [study plan](docs/study-plan.md) has a 6-week track and a 14-day intensive.

**Are these real exam questions?** No. Every question is original and written for this kit. Sharing real exam items violates the exam agreement, and memorizing a question bank doesn't prepare you for scenario questions.

**Does it cost anything?** No. The Study Studio and the question bank are free and need no account. The optional labs call the Claude API with your own key, and each lab states its estimated cost.

**Can I use it offline or on my phone?** Yes. Install the Study Studio and it works with no connection. Use Settings → Export / Import to move your progress between devices.

## License and contributions

Licensed under [CC BY-NC-ND 4.0](LICENSE): you can download it, study with it and share it unchanged with credit. Commercial use and distributing modified versions are not allowed. This repository does not accept pull requests; see [CONTRIBUTING.md](CONTRIBUTING.md).

**Questions or feedback?** Use [Discussions](https://github.com/davidsanserra/claude-certified-architect-professional/discussions): ask about a question, report an error, or share how your exam went.

*Claude and Claude Certified Architect are trademarks of Anthropic. This project is independent and unofficial.*
