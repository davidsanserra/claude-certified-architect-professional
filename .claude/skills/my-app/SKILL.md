---
name: my-app
description: Build and publish the learner's own private Study Studio app (a Claude artifact) with their exam date, daily hours and answers already loaded, or refresh it after they studied in chat. Use when the learner says "make my app", "my own app", "update my app", "I want it on my phone", and at the end of study-setup.
---

# My app: the learner's private Study Studio

Goal: every learner gets their own copy of the Study Studio, published as a **private artifact** on their Claude account. It opens with their plan already set, keeps progress in their account (same progress on phone and laptop), and grades Feynman explanations with Claude.

All your replies go in the `language` from `my/profile.json`. The app itself stays in English, like the exam.

## 1. Check
- No `my/profile.json`? Run the `study-setup` skill first.
- No Artifact tool in this session (for example a plain terminal without a Claude account)? Go to "Without the Artifact tool" below.

## 2. Build
Run `python tools/build_studio.py --app`. It writes `my/app/` (git-ignored):
- `my/app/index.html`: the Studio page without the public site's head tags.
- `my/app/data/`: `meta.json`, `questions.json`, `cards.json`, plus the learner's `profile.json` and `progress.json`.

## 3. Publish
Publish with the Artifact tool. Follow that tool's own rules first (its quickstart, and its capabilities skill before passing `capabilities`).
- `file_path`: `my/app/index.html`
- `files`: `data/meta.json`, `data/questions.json`, `data/cards.json`, `data/profile.json`, `data/progress.json`, each from `my/app/data/`. Leave out `profile.json` or `progress.json` if the build did not write them.
- `capabilities`: `{"db": {}, "user": {}, "sample": {}, "downloads": true}`
  - `db` + `user`: progress saved privately per person in their Claude account.
  - `sample`: Claude grades Feynman explanations in the app.
  - `downloads`: Settings → Export saves a backup file.
- First publish: title `My CCAR-P Study Studio`, icon `study`. Then write the returned link to `my/app/artifact.json` as `{"url": "<link>", "published": "<today>"}`.
- Later publishes: read `my/app/artifact.json` and pass its `url`, so the same app is updated and the learner's link keeps working. If the link no longer opens (they deleted the app), publish a new one and replace the file.

The app is private: only the learner can open it. It holds their profile and answers, so never share it for them and never put its link in a commit, a public branch or a message to someone else.

## 4. Check it works
Read the learner's saved state once with the artifact database tool: collection `data/users/me`, document `state`. Read only. The page owns that document, so never write to it.
- Empty before the learner has opened the app: normal. Say so.
- After they open it: it shows their exam date, hours and answered questions. Tell them what you saw in one line.

## 5. Tell the learner (short)
- The link, and that the app is also in their artifacts on claude.ai and in the Claude mobile app. Suggest pinning it.
- Progress follows their Claude account, so phone and laptop show the same thing.
- It needs a connection. With no signal (on the metro, on a plane), use the public Study Studio installed as an app, then bring that progress in with Settings → Export there and Settings → Import here. Import merges, so nothing is lost.

## Refreshing the app
Run steps 2 and 3 again when:
- the learner answered questions here in chat or in the CLI (`quiz.py record`), so the app counts them;
- the date or hours changed in `study-setup`;
- the question bank or flashcards changed (after `git pull`).

The app only adds answers it has not seen. Republishing never overwrites progress made in the app.

## Coaching from the app's progress
Answers given in the app stay in the app. To coach from them, read `data/users/me` / `state` (read only): `q` holds each question's attempts (`n`), correct answers (`ok`) and last result (`last`); `feyn` the Feynman scores per objective; `mocks` the mock results; `settings` the date and hours. Use it to pick weak objectives. Do not copy it into `progress/progress.json`.

## Without the Artifact tool
Say plainly that a private app needs Claude with artifacts (the Claude desktop app, or claude.ai/code), then give the two alternatives:
- `python tools/studio.py`: the same Studio on their computer, with their profile and answers loaded.
- The public Study Studio, installed on the phone. Set the same date and hours there. Move progress with Export / Import.
