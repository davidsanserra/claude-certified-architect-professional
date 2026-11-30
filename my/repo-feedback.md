# Repo / product feedback (from validating with my own case)

Corrections to apply before publishing. Personal file (git-ignored).

| # | Date | Feedback | Status |
|---|---|---|---|
| 1 | 2026-11-30 | If moving the exam is recommended, the learner can refuse and keep the date with very high effort. After the diagnostic, say clearly "not ready, won't make it in time", offer "keep the date and go all in", and let them decide again as they progress. | Done: Studio all-in mode + daily pace check; `make_plan` readiness/effort; `quiz.py brief` pace check + checkpoint gate; study-setup and today skills |
| 2 | 2026-11-30 | Usable on mobile and desktop, offline too (e.g. on the metro). | Done locally: Studio is an installable PWA (manifest, icons, service worker, offline cache versioned by build_studio), offline badge, Export/Import progress between devices. Pending: HTTPS host. Decision: wait for GitHub Pages at publish time (Pages workflow deploys studio/; personal files are git-ignored so they never ship) |
