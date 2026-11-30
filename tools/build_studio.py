"""Build the Study Studio data files from the repository sources.

    python tools/build_studio.py          # data for the Studio
    python tools/build_studio.py --app    # also the learner's personal app in my/app/

Reads   docs/exam-blueprint.md   (domains, objectives, exam patterns)
        docs/conventions.md      (trap taxonomy)
        question_bank/d*.json    (scenario questions)
        flashcards/cards.json    (decision-rule flashcards)
Writes  studio/data/meta.json, studio/data/questions.json, studio/data/cards.json
        studio/data/profile.json, studio/data/progress.json  (personal, git-ignored:
        copied from my/profile.json and progress/progress.json when they exist, so the
        Studio picks up the exam date, daily hours and answers given in Claude Code)

--app    also writes my/app/ (git-ignored): the same page with the web-only head tags
         (SEO, manifest, icons) removed, plus a copy of the data files. Claude publishes
         that folder as the learner's private artifact (see .claude/skills/my-app).

`studio/index.html` is hand-written and loads those three files by relative URL,
so after editing questions or flashcards you only need to re-run this script and
republish the artifact (see README → Study Studio).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "studio" / "data"

WEIGHTS = {
    "dec7": {1: 18, 2: 13, 3: 21, 4: 17, 5: 16, 6: 7, 7: 8},
    "nov": {1: 17, 2: 13, 3: 19, 4: 16, 5: 14, 6: 14, 7: 7},
}
SHORT = {1: "Design", 2: "Models & Context", 3: "Integration", 4: "Evaluation",
         5: "Governance", 6: "Stakeholders", 7: "DevProd"}


def parse_blueprint(text: str) -> tuple[list[dict], dict, list[str]]:
    domains, objectives, patterns = [], {}, []
    for m in re.finditer(r"^### D(\d) — (.+?) \((\d+)%\)", text, re.M):
        d = int(m.group(1))
        domains.append({"id": d, "name": m.group(2).strip(), "short": SHORT[d],
                        "weight": WEIGHTS["dec7"][d], "weightNov": WEIGHTS["nov"][d]})
    for m in re.finditer(r"^- \[[ x]\] \*\*(D\d\.\d+) (.+?)\*\* — (.+)$", text, re.M):
        objectives[m.group(1)] = {"title": m.group(2).strip(), "desc": m.group(3).strip()}
    sec = text.split("## Style of the official sample questions", 1)
    if len(sec) == 2:
        patterns = [re.sub(r"\*\*", "", m.group(1)).strip()
                    for m in re.finditer(r"^\d+\. (.+)$", sec[1], re.M)]
    return domains, objectives, patterns


def parse_traps(text: str) -> dict:
    traps = {}
    for m in re.finditer(r"^\| `([a-z-]+)` \| (.+?) \|$", text, re.M):
        traps[m.group(1)] = m.group(2).strip()
    return traps


def build_app() -> None:
    """my/app/: the Studio as a self-contained page for a private Claude artifact."""
    app = ROOT / "my" / "app"
    (app / "data").mkdir(parents=True, exist_ok=True)
    html = (ROOT / "studio" / "index.html").read_text(encoding="utf-8")
    fonts = html.index('<link href="https://fonts.googleapis.com/css2')
    html = ('<title>My CCAR-P Study Studio</title>\n'
            '<meta name="claude:viewport-fit-sides" content="cover">\n' + html[fonts:])
    html = re.sub(r"[ \t]*<noscript>.*?</noscript>\n?", "", html, flags=re.S)
    (app / "index.html").write_text(html, encoding="utf-8", newline="\n")
    for old in (app / "data").glob("*.json"):
        old.unlink()
    names = []
    for f in sorted(OUT.glob("*.json")):
        (app / "data" / f.name).write_bytes(f.read_bytes())
        names.append(f.name)
    print(f"my/app/index.html + data/ ({', '.join(names)})  personal app, ready to publish")


def main() -> int:
    blueprint = (ROOT / "docs" / "exam-blueprint.md").read_text(encoding="utf-8")
    conventions = (ROOT / "docs" / "conventions.md").read_text(encoding="utf-8")
    domains, objectives, patterns = parse_blueprint(blueprint)
    traps = parse_traps(conventions)
    errors: list[str] = []
    if len(domains) != 7:
        errors.append(f"blueprint: expected 7 domains, parsed {len(domains)}")
    if len(objectives) < 30:
        errors.append(f"blueprint: only {len(objectives)} objectives parsed")

    questions = []
    for f in sorted((ROOT / "question_bank").glob("d*.json")):
        for q in json.loads(f.read_text(encoding="utf-8")):
            wrong = set(q["options"]) - set(q["answer"])
            t = q.get("traps", {})
            if t and set(t) != wrong:
                errors.append(f"{q['id']}: traps {sorted(t)} != wrong options {sorted(wrong)}")
            for tag in t.values():
                if tag not in traps:
                    errors.append(f"{q['id']}: unknown trap tag '{tag}'")
            if q["objective"] not in objectives:
                errors.append(f"{q['id']}: unknown objective {q['objective']}")
            questions.append({k: q[k] for k in (
                "id", "domain", "objective", "difficulty", "scenario", "question", "select",
                "options", "answer", "rationale", "distractors") if k in q}
                | {"traps": t, "refs": [r for r in q.get("refs", []) if r.startswith("https://")]})

    cards_path = ROOT / "flashcards" / "cards.json"
    cards = json.loads(cards_path.read_text(encoding="utf-8")) if cards_path.exists() else []
    seen = set()
    for c in cards:
        if c["id"] in seen:
            errors.append(f"duplicate card id {c['id']}")
        seen.add(c["id"])
        if c.get("objective") not in objectives:
            errors.append(f"{c['id']}: unknown objective {c.get('objective')}")

    if errors:
        print("Build failed:\n  " + "\n  ".join(errors))
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"domains": domains, "objectives": objectives, "traps": traps, "patterns": patterns,
            "exam": {"items": 70, "scored": 60, "minutes": 120, "cut": 720}}
    for name, data in (("meta", meta), ("questions", questions), ("cards", cards)):
        p = OUT / f"{name}.json"
        p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{p.relative_to(ROOT)}  {p.stat().st_size / 1024:.0f} KB")
    for src, dst in ((ROOT / "my" / "profile.json", OUT / "profile.json"),
                     (ROOT / "progress" / "progress.json", OUT / "progress.json")):
        if src.exists():
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"{dst.relative_to(ROOT)}  (personal, from {src.relative_to(ROOT)})")
        elif dst.exists():
            dst.unlink()
    # bump the offline cache: the service worker's VERSION is a hash of the shared app files
    sw = ROOT / "studio" / "sw.js"
    if sw.exists():
        h = hashlib.sha256()
        for f in ["index.html", "manifest.webmanifest", "data/meta.json", "data/questions.json", "data/cards.json"]:
            fp = ROOT / "studio" / f
            if fp.exists():
                h.update(fp.read_bytes())
        ver = h.hexdigest()[:10]
        txt = sw.read_text(encoding="utf-8")
        new = re.sub(r'^const VERSION = "[^"]*";', f'const VERSION = "{ver}";', txt, count=1, flags=re.M)
        if new != txt:
            sw.write_text(new, encoding="utf-8")
        print(f"studio/sw.js  offline cache {ver}")
    if "--app" in sys.argv[1:]:
        build_app()
    print(f"{len(questions)} questions · {len(cards)} cards · {len(objectives)} objectives · {len(traps)} trap tags")
    return 0


if __name__ == "__main__":
    sys.exit(main())
