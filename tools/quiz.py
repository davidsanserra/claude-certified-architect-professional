"""CCAR-P practice engine.

Commands:
  python tools/quiz.py practice [-d 3] [-o D3.8] [-n 10] [--tutor]   adaptive practice
  python tools/quiz.py mock [--guide dec7|nov] [-n 60]               timed, weighted mock exam
  python tools/quiz.py review                                         spaced repetition (Leitner) of what is due today
  python tools/quiz.py stats                                          report by domain/objective + readiness
  python tools/quiz.py validate                                       validates the question bank

Commands for Claude Code (JSON in/out, so the coach never scores from memory):
  python tools/quiz.py brief                                          session status (used by the SessionStart hook)
  python tools/quiz.py next [-d 3] [-o D3.8] [-n 5] [--due] [--diagnostic]   next question IDs to ask
  python tools/quiz.py show D3-001                                    a question WITHOUT its answer
  python tools/quiz.py record D3-001 C [--conf 1-3] [--mode practice|diagnostic|mock]   score + explanation

Progress is saved to progress/progress.json (not under version control).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK_DIR = ROOT / "question_bank"
PROGRESS_FILE = ROOT / "progress" / "progress.json"

WEIGHTS = {
    "dec7": {1: 18, 2: 13, 3: 21, 4: 17, 5: 16, 6: 7, 7: 8},
    "nov": {1: 17, 2: 13, 3: 19, 4: 16, 5: 14, 6: 14, 7: 7},
}
DOMAIN_NAMES = {
    1: "Solution Design & Architecture",
    2: "Models, Prompting & Context",
    3: "Integration",
    4: "Evaluation, Testing & Optimization",
    5: "Governance, Safety & Risk",
    6: "Stakeholder Comm. & Lifecycle",
    7: "DevProd & Operational Enablement",
}
LEITNER_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 16}  # box -> days until the next review
REQUIRED = {"id", "domain", "objective", "scenario", "question", "select", "options", "answer", "rationale"}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- data
def load_bank() -> list[dict]:
    questions = []
    for f in sorted(BANK_DIR.glob("d*.json")):
        questions.extend(json.loads(f.read_text(encoding="utf-8")))
    return questions


def load_progress() -> dict:
    if PROGRESS_FILE.exists():
        return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    return {"cards": {}, "history": [], "mocks": []}


def save_progress(p: dict) -> None:
    PROGRESS_FILE.parent.mkdir(exist_ok=True)
    PROGRESS_FILE.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")


def card(p: dict, qid: str) -> dict:
    return p["cards"].setdefault(qid, {"box": 1, "due": date.today().isoformat(), "seen": 0, "correct": 0})


TRAP_TAGS = {
    "trust-the-model": "relies on prompt instructions where a deterministic control is needed",
    "symptom-not-mechanism": "reduces a failure without removing its cause",
    "no-trade-off": "claims every constraint is met at no cost",
    "detective-not-preventive": "detects after the fact where prevention is required",
    "wrong-binding-constraint": "optimizes a constraint that isn't the binding one",
    "over-engineering": "heavier pattern, model, or process than needed",
    "excess-privilege": "keeps or grants access the task does not need",
    "violates-hard-constraint": "breaks an explicitly stated hard requirement",
    "misdiagnosis": "blames the wrong component",
}


def traps_hit(q: dict, picks: list[str]) -> list[str]:
    return [q.get("traps", {})[x] for x in picks if x not in q["answer"] and x in q.get("traps", {})]


def record(p: dict, q: dict, ok: bool, confidence: int | None, mode: str, picks: list[str] | None = None) -> None:
    c = card(p, q["id"])
    c["seen"] += 1
    c["correct"] += int(ok)
    c["box"] = min(c["box"] + 1, 5) if ok else 1
    c["due"] = (date.today() + timedelta(days=LEITNER_DAYS[c["box"]])).isoformat()
    p["history"].append({"id": q["id"], "domain": q["domain"], "objective": q["objective"], "ok": ok,
                         "conf": confidence, "mode": mode, "date": date.today().isoformat(),
                         "traps": traps_hit(q, picks or [])})


# ---------------------------------------------------------------- display
def wrap(text: str, width: int = 100) -> str:
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            if len(line) + len(word) + 1 > width:
                out.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        out.append(line)
    return "\n".join(out)


def show_question(q: dict, idx: int, total: int) -> None:
    print("\n" + "═" * 100)
    print(f"[{idx}/{total}]  {q['id']} · D{q['domain']} {DOMAIN_NAMES[q['domain']]} · objective {q['objective']}"
          f" · difficulty {q.get('difficulty', '?')}")
    print("─" * 100)
    print(wrap(q["scenario"]))
    print()
    print(wrap(q["question"]))
    n = q["select"]
    print(f"(Select {n})" if n > 1 else "(Select 1)")
    for letter, text in q["options"].items():
        print(wrap(f"  {letter}. {text}"))


def safe_input(prompt: str) -> str | None:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


def ask_answer(q: dict) -> list[str] | None:
    valid = set(q["options"])
    while True:
        raw = safe_input("Your answer (e.g., B or A,C; 's' to skip, 'q' to quit): ")
        if raw is None:
            return None
        raw = raw.strip().upper().replace(" ", "")
        if raw == "Q":
            return None
        if raw == "S":
            return []
        picks = [x for x in raw.replace(",", "") if x]
        if len(picks) == q["select"] and set(picks) <= valid:
            return sorted(picks)
        print(f"  I need exactly {q['select']} letter(s) from {''.join(sorted(valid))}.")


def ask_confidence() -> int | None:
    raw = (safe_input("Confidence? 1=low 2=medium 3=high (Enter to skip): ") or "").strip()
    return int(raw) if raw in {"1", "2", "3"} else None


def explain(q: dict, picks: list[str]) -> None:
    ok = picks == sorted(q["answer"])
    print(("✅ Correct." if ok else f"❌ Incorrect. Correct answer: {', '.join(q['answer'])}"))
    print(wrap("Why: " + q["rationale"]))
    for letter in picks:
        if letter not in q["answer"] and q.get("distractors", {}).get(letter):
            tag = q.get("traps", {}).get(letter)
            print(wrap(f"Your option {letter} fails because: {q['distractors'][letter]}"))
            if tag:
                print(f"  ⚑ Trap: {tag} — {TRAP_TAGS.get(tag, '')}")
    if q.get("refs"):
        print("Refs: " + " | ".join(q["refs"]))


def tutor(q: dict, picks: list[str]) -> None:
    """Socratic tutor with Claude: doesn't give the answer, guides the reasoning."""
    try:
        sys.path.insert(0, str(ROOT))
        from tools.claude_helpers import ask
    except Exception as e:  # no SDK / no credentials
        print(f"(Tutor unavailable: {e})")
        return
    system = ("You are a Socratic tutor for the Claude Certified Architect – Professional exam. "
              "Respond in English, 150 words maximum. Do not repeat the official explanation: identify the "
              "student's reasoning error (which binding constraint they ignored or which control they confused) "
              "and end with ONE question that helps them generalize the lesson to another scenario.")
    payload = json.dumps({k: q[k] for k in ("scenario", "question", "options", "answer", "rationale")},
                         ensure_ascii=False)
    print("\n🧑‍🏫 Tutor:\n" + wrap(ask(f"Question: {payload}\nThe student chose: {picks}", system=system,
                                         effort="low", max_tokens=2000)))


# ---------------------------------------------------------------- selection
def weakness_score(p: dict, q: dict) -> float:
    """Higher = higher priority: unseen, missed, low box, overdue."""
    c = p["cards"].get(q["id"])
    if not c:
        return 2.0 + random.random()
    acc = c["correct"] / c["seen"] if c["seen"] else 0
    overdue = (date.today() - date.fromisoformat(c["due"])).days
    return (1 - acc) + (5 - c["box"]) * 0.2 + max(overdue, 0) * 0.05 + random.random() * 0.3


def weighted_sample(bank: list[dict], n: int, weights: dict[int, int]) -> list[dict]:
    by_domain = defaultdict(list)
    for q in bank:
        by_domain[q["domain"]].append(q)
    total_w = sum(weights[d] for d in by_domain)
    picked = []
    for d, qs in by_domain.items():
        k = min(len(qs), round(n * weights[d] / total_w))
        picked += random.sample(qs, k)
    random.shuffle(picked)
    return picked


# ---------------------------------------------------------------- commands
def run_session(questions: list[dict], p: dict, mode: str, use_conf: bool, use_tutor: bool,
                feedback: bool = True) -> list[tuple[dict, bool, list[str]]]:
    results = []
    for i, q in enumerate(questions, 1):
        show_question(q, i, len(questions))
        picks = ask_answer(q)
        if picks is None:
            break
        conf = ask_confidence() if use_conf else None
        ok = picks == sorted(q["answer"])
        record(p, q, ok, conf, mode, picks)
        results.append((q, ok, picks))
        if feedback:
            explain(q, picks)
            if use_tutor and not ok and (safe_input("Ask the tutor? (t/Enter): ") or "").strip().lower() == "t":
                tutor(q, picks)
        save_progress(p)
    return results


def cmd_practice(args) -> None:
    bank, p = load_bank(), load_progress()
    pool = [q for q in bank if (not args.domain or q["domain"] == args.domain)
            and (not args.objective or q["objective"] == args.objective)]
    if not pool:
        sys.exit("No questions match that filter.")
    pool.sort(key=lambda q: weakness_score(p, q), reverse=True)
    results = run_session(pool[: args.n], p, "practice", use_conf=True, use_tutor=args.tutor)
    if results:
        print(f"\nSession: {sum(ok for _, ok, _ in results)}/{len(results)} correct.")


def cmd_review(args) -> None:
    bank, p = load_bank(), load_progress()
    today = date.today().isoformat()
    due = [q for q in bank if q["id"] in p["cards"] and p["cards"][q["id"]]["due"] <= today]
    if not due:
        print("Nothing due today 🎉  Try `practice` to see new questions.")
        return
    random.shuffle(due)
    run_session(due, p, "review", use_conf=True, use_tutor=args.tutor)


def scaled_estimate(pct: float) -> int:
    """Linear approximation 0–100% → 100–1000. NOT the official scale (unknown); for guidance only."""
    return round(100 + 900 * pct)


def cmd_mock(args) -> None:
    bank, p = load_bank(), load_progress()
    weights = WEIGHTS[args.guide]
    questions = weighted_sample(bank, args.n, weights)
    minutes = round(120 * len(questions) / 70) if args.guide == "dec7" else round(120 * len(questions) / 63)
    print(f"Mock exam: {len(questions)} questions, {minutes} min (real pace ≈1.7 min/item). No feedback until the end.")
    if safe_input("Press Enter to start…") is None:
        return
    start = time.time()
    results = run_session(questions, p, "mock", use_conf=False, use_tutor=False, feedback=False)
    elapsed = (time.time() - start) / 60
    if not results:
        return
    per = defaultdict(lambda: [0, 0])
    for q, ok, _ in results:
        per[q["domain"]][0] += ok
        per[q["domain"]][1] += 1
    # score weighted by blueprint weight (as the exam weights by number of items)
    pct_weighted = sum(weights[d] * c / t for d, (c, t) in per.items()) / sum(weights[d] for d in per)
    est = scaled_estimate(pct_weighted)
    print("\n" + "═" * 60 + "\nMOCK EXAM RESULT")
    for d in sorted(per):
        c, t = per[d]
        print(f"  D{d} {DOMAIN_NAMES[d]:<36} {c:>2}/{t:<2} {100 * c / t:5.0f}%")
    print(f"Time: {elapsed:.0f} of {minutes} min.  Weighted accuracy: {100 * pct_weighted:.0f}%")
    print(f"Estimated scaled score (linear, for guidance only): {est}/1000 → {'PASS' if est >= 720 else 'FAIL'} (cutoff 720)")
    p["mocks"].append({"date": date.today().isoformat(), "n": len(results), "pct": pct_weighted,
                       "est": est, "minutes": round(elapsed), "guide": args.guide})
    save_progress(p)
    if (safe_input("\nSee explanations for the ones you missed? (y/Enter): ") or "").strip().lower() == "y":
        for q, ok, picks in results:
            if not ok:
                show_question(q, 0, 0)
                explain(q, picks)


def cmd_stats(args) -> None:
    bank, p = load_bank(), load_progress()
    hist = p["history"]
    if not hist:
        print("No history yet. Start with: python tools/quiz.py practice")
        return
    by_dom, by_obj = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for h in hist:
        by_dom[h["domain"]][0] += h["ok"]
        by_dom[h["domain"]][1] += 1
        by_obj[h["objective"]][0] += h["ok"]
        by_obj[h["objective"]][1] += 1
    bank_by_dom = Counter(q["domain"] for q in bank)
    seen_by_dom = Counter(q["domain"] for q in bank if q["id"] in p["cards"])
    print("Domain                                   accuracy  seen/bank")
    readiness = 0.0
    for d in range(1, 8):
        c, t = by_dom.get(d, [0, 0])
        acc = c / t if t else 0
        cov = seen_by_dom[d] / bank_by_dom[d] if bank_by_dom[d] else 0
        readiness += WEIGHTS["dec7"][d] * acc * cov
        bar = "█" * round(acc * 20)
        print(f"  D{d} {DOMAIN_NAMES[d]:<36} {100 * acc:5.0f}%  {seen_by_dom[d]:>3}/{bank_by_dom[d]:<3} {bar}")
    print(f"\nReadiness index (accuracy × coverage, weighted): {readiness:.0f}/100")
    weak = sorted(((c / t, o, t) for o, (c, t) in by_obj.items() if t >= 2))[:5]
    if weak:
        print("Weakest objectives: " + ", ".join(f"{o} ({100 * a:.0f}%, n={t})" for a, o, t in weak))
    conf = [h for h in hist if h.get("conf")]
    if conf:
        print("Calibration (does your confidence predict accuracy?):")
        for level, name in ((3, "high"), (2, "medium"), (1, "low")):
            hs = [h for h in conf if h["conf"] == level]
            if hs:
                print(f"  {name:<6} confidence: {100 * sum(h['ok'] for h in hs) / len(hs):3.0f}% correct (n={len(hs)})")
        high = [h for h in conf if h["conf"] == 3]
        if high and sum(h["ok"] for h in high) / len(high) < 0.8:
            print("  ⚠️  Overconfidence: you miss >20% of what you mark as 'high'. Review the distractors.")
    trap_counts = Counter(t for h in hist for t in h.get("traps", []))
    if trap_counts:
        print("Trap profile (the reasoning errors behind your misses):")
        for tag, n in trap_counts.most_common(5):
            print(f"  {n:>3} × {tag:<26} {TRAP_TAGS.get(tag, '')}")
    if p["mocks"]:
        print("Mock exams: " + "  ".join(f"{m['date']}: {m['est']}" for m in p["mocks"][-5:]))
    today = date.today().isoformat()
    print(f"Cards due today: {sum(1 for c in p['cards'].values() if c['due'] <= today)}")


# ---------------------------------------------------------------- Claude Code commands
def _by_id(bank: list[dict], qid: str) -> dict:
    for q in bank:
        if q["id"].upper() == qid.upper():
            return q
    sys.exit(json.dumps({"error": f"unknown question id {qid}"}))


def cmd_show(args) -> None:
    q = _by_id(load_bank(), args.id)
    print(json.dumps({k: q[k] for k in ("id", "domain", "objective", "difficulty", "scenario", "question", "select", "options") if k in q},
                     ensure_ascii=False, indent=1))


def cmd_next(args) -> None:
    bank, p = load_bank(), load_progress()
    if args.diagnostic:
        from make_plan import pick_diagnostic
        ids = pick_diagnostic(bank)
        print(json.dumps(ids[::2] if args.quick else ids))
        return
    pool = [q for q in bank if (not args.domain or q["domain"] == args.domain)
            and (not args.objective or q["objective"] == args.objective)]
    if args.due:
        today = date.today().isoformat()
        pool = [q for q in pool if q["id"] in p["cards"] and p["cards"][q["id"]]["due"] <= today]
    pool.sort(key=lambda q: weakness_score(p, q), reverse=True)
    print(json.dumps([q["id"] for q in pool[: args.n]]))


def cmd_record(args) -> None:
    bank, p = load_bank(), load_progress()
    q = _by_id(bank, args.id)
    picks = sorted(set(args.picks.upper().replace(",", "").replace(" ", "")))
    if not picks or not set(picks) <= set(q["options"]):
        sys.exit(json.dumps({"error": f"picks must be letters from {''.join(q['options'])}"}))
    ok = picks == sorted(q["answer"])
    record(p, q, ok, args.conf, args.mode, picks)
    save_progress(p)
    wrong = [x for x in picks if x not in q["answer"]]
    out = {"id": q["id"], "ok": ok, "your_picks": picks, "answer": q["answer"], "rationale": q["rationale"],
           "wrong_picks": [{"letter": x, "why": q.get("distractors", {}).get(x, ""), "trap": q.get("traps", {}).get(x),
                            "trap_definition": TRAP_TAGS.get(q.get("traps", {}).get(x, ""), "")} for x in wrong],
           "other_options": {x: {"why": q.get("distractors", {}).get(x, ""), "trap": q.get("traps", {}).get(x)}
                             for x in q["options"] if x not in q["answer"] and x not in picks},
           "refs": q.get("refs", [])}
    if args.mode == "diagnostic":  # no feedback during the diagnostic: the coach reveals it at the end
        out = {"id": q["id"], "recorded": True}
    print(json.dumps(out, ensure_ascii=False, indent=1))


def cmd_brief(args) -> None:
    """Short status for the start of a Claude Code session."""
    prof_path = ROOT / "my" / "profile.json"
    if not prof_path.exists():
        print("CCAR-P study kit: no learner profile yet (my/profile.json). Before anything else, run the "
              "study-setup skill: ask study language, exam date and daily hours, run the diagnostic, check feasibility, "
              "write the plan.")
        return
    prof = json.loads(prof_path.read_text(encoding="utf-8"))
    p = load_progress()
    today = date.today().isoformat()
    due = sum(1 for c in p["cards"].values() if c["due"] <= today)
    done = [h for h in p["history"] if h.get("date") == today]
    lines = [f"CCAR-P learner profile: language={prof.get('language')}, exam={prof.get('exam_date')}, "
             f"hours/day={prof.get('hours_per_day')}. Coach in that language; keep exam terms in English."]
    try:
        from make_plan import build
        plan = build(date.fromisoformat(prof["exam_date"]), prof.get("hours_per_day"))
    except Exception as e:  # never break session start
        plan = {"error": str(e)}
    if "error" in plan:
        lines.append(f"Plan unavailable ({plan['error']}). If the exam date has passed, ask how it went and offer /study-setup.")
    else:
        t = plan["days"][0]
        f = plan["feasibility"]
        lines.append(f"{plan['days_left']} day(s) to the exam. {plan['guide_note']}")
        if "verdict" in f:
            lines.append(f"Feasibility: {f['verdict']} (needs ~{f['required_minutes'] / 60:.1f} h, has ~{f['available_minutes'] / 60:.1f} h).")
        if prof.get("plan_mode") == "keep_date":
            from make_plan import pace
            pc = pace(f.get("verdict"))
            lines.append(f"The learner chose to KEEP the date against the advice, at {prof.get('hours_per_day')} h/day. "
                         f"Pace check: {pc}." + {
                             "on_track": " Say so in one line and encourage them.",
                             "slipping": " Say it in one line: they need a bit more today, or accept triage on the lightest domains.",
                             "behind": " Be direct: at this pace they won't cover the plan. Offer the decision again: move the exam "
                                       f"(earliest {f.get('options', {}).get('move_exam', {}).get('earliest_date', '?')}), "
                                       "raise the hours, or keep going with triage. Their call; don't nag after they decide.",
                         }.get(pc, ""))
        gate = [h for h in p["history"] if h.get("mode") == "mock"
                and h.get("date", "") >= (date.today() - timedelta(days=2)).isoformat()]
        if len(gate) >= 15:
            acc = sum(1 for h in gate if h.get("ok")) / len(gate)
            if acc < 0.65:
                lines.append(f"Checkpoint gate: the latest mock scored {acc:.0%} (< 65%). Recommend moving the exam, "
                             "and let the learner decide.")
        lines.append(f"Today ({t['kind']}, ~{t['minutes']} min, focus {', '.join('D' + str(d) for d in t['focus']) or '-'}): "
                     + "; ".join(t["tasks"]))
    lines.append(f"Done today: {sum(1 for h in done if h.get('mode') != 'mock')} questions answered. Due for review: {due}.")
    lines.append("Open the session by showing today's tasks briefly in the learner's language, then offer /today or /quiz.")
    print("\n".join(lines))


def cmd_validate(args) -> None:
    bank = load_bank()
    errors, ids = [], Counter(q.get("id") for q in bank)
    for q in bank:
        qid = q.get("id", "?")
        missing = REQUIRED - set(q)
        if missing:
            errors.append(f"{qid}: missing fields {sorted(missing)}")
            continue
        if ids[qid] > 1:
            errors.append(f"{qid}: duplicate id")
        if len(q["answer"]) != q["select"]:
            errors.append(f"{qid}: select={q['select']} but answer={q['answer']}")
        if not set(q["answer"]) <= set(q["options"]):
            errors.append(f"{qid}: answer not in options")
        if not str(q["objective"]).startswith(f"D{q['domain']}."):
            errors.append(f"{qid}: objective {q['objective']} does not match domain {q['domain']}")
        traps = q.get("traps")
        if traps is not None:
            wrong = set(q["options"]) - set(q["answer"])
            if set(traps) != wrong:
                errors.append(f"{qid}: traps cover {sorted(traps)}, wrong options are {sorted(wrong)}")
            bad = sorted(set(traps.values()) - set(TRAP_TAGS))
            if bad:
                errors.append(f"{qid}: unknown trap tags {bad}")
    untagged = [q.get("id") for q in bank if "traps" not in q]
    if untagged:
        print(f"Questions without traps: {len(untagged)} ({', '.join(untagged[:5])}{'…' if len(untagged) > 5 else ''})")
    cards_path = ROOT / "flashcards" / "cards.json"
    if cards_path.exists():
        cards = json.loads(cards_path.read_text(encoding="utf-8"))
        cids = Counter(c.get("id") for c in cards)
        for c in cards:
            cid = c.get("id", "?")
            if cids[cid] > 1:
                errors.append(f"{cid}: duplicate card id")
            if c.get("kind") not in {"rule", "contrast", "trap", "number"}:
                errors.append(f"{cid}: bad kind {c.get('kind')}")
            if not str(c.get("objective", "")).startswith(f"D{c.get('domain')}."):
                errors.append(f"{cid}: objective/domain mismatch")
            if not c.get("front") or not c.get("back"):
                errors.append(f"{cid}: empty front/back")
        print(f"{len(cards)} flashcards · by domain {dict(sorted(Counter(c.get('domain') for c in cards).items()))}")
    letters = Counter(a for q in bank for a in q.get("answer", []))
    longest = sum(1 for q in bank if q.get("select") == 1 and q.get("options")
                  and max(q["options"], key=lambda k: len(q["options"][k])) in q.get("answer", []))
    singles = sum(1 for q in bank if q.get("select") == 1)
    print(f"{len(bank)} questions · by domain {dict(sorted(Counter(q['domain'] for q in bank).items()))}")
    print(f"Correct letters: {dict(sorted(letters.items()))}")
    if singles:
        print(f"Correct = longest option in {longest}/{singles} ({100 * longest / singles:.0f}%) — ideally < 40%")
    print("\n".join(errors) if errors else "✅ No schema errors.")
    sys.exit(1 if errors else 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("practice")
    sp.add_argument("-d", "--domain", type=int)
    sp.add_argument("-o", "--objective")
    sp.add_argument("-n", type=int, default=10)
    sp.add_argument("--tutor", action="store_true", help="offers a Claude tutor when you miss a question (uses the API)")
    sm = sub.add_parser("mock")
    sm.add_argument("--guide", choices=["dec7", "nov"], default="dec7")
    sm.add_argument("-n", type=int, default=60)
    sr = sub.add_parser("review")
    sr.add_argument("--tutor", action="store_true")
    sub.add_parser("stats")
    sub.add_parser("validate")
    sub.add_parser("brief")
    sn = sub.add_parser("next")
    sn.add_argument("-d", "--domain", type=int)
    sn.add_argument("-o", "--objective")
    sn.add_argument("-n", type=int, default=5)
    sn.add_argument("--due", action="store_true", help="only questions due for review")
    sn.add_argument("--diagnostic", action="store_true", help="the 14 diagnostic IDs (2 per domain)")
    sn.add_argument("--quick", action="store_true", help="with --diagnostic: 7 IDs, one per domain")
    ss = sub.add_parser("show")
    ss.add_argument("id")
    sc = sub.add_parser("record")
    sc.add_argument("id")
    sc.add_argument("picks", help="letters, e.g. C or B,D")
    sc.add_argument("--conf", type=int, choices=[1, 2, 3])
    sc.add_argument("--mode", default="practice", choices=["practice", "review", "diagnostic", "mock"])
    args = ap.parse_args()
    {"practice": cmd_practice, "mock": cmd_mock, "review": cmd_review, "stats": cmd_stats, "validate": cmd_validate,
     "brief": cmd_brief, "next": cmd_next, "show": cmd_show, "record": cmd_record}[args.cmd](args)


if __name__ == "__main__":
    main()
