---
name: release-notes
description: Generates release notes for a version from the commits and PRs merged since the last tag, in ACME's format. Use it when someone asks for release notes, a changelog, or a release summary.
---

# Release notes (ACME format)

1. Identify the last tag with `git describe --tags --abbrev=0` and list the commits since it with
   `git log <tag>..HEAD --oneline`.
2. Group the changes into: **New features**, **Fixes**, **Breaking changes**,
   **Security**. Ignore formatting-only or CI-only commits.
3. For each entry: one line in user-facing (non-technical) language, a reference to the PR (`#123`), and, if the
   commit has a `Co-Authored-By: Claude` trailer, keep it in the internal changelog (traceability).
4. If there are breaking changes, add a "How to migrate" section with concrete steps.
5. Don't publish anything: leave the draft in `RELEASE_NOTES.md` for the release manager to review.
