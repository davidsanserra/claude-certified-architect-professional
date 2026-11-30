"""Diagnostic, feasibility check and day-by-day study plan up to the exam date.

    python tools/make_plan.py --pick-diagnostic                      # 14 question IDs (2 per domain) for a baseline
    python tools/make_plan.py --exam 2026-12-05 --hours 2            # Markdown plan + feasibility verdict
    python tools/make_plan.py --exam 2026-12-05 --hours 2 --json     # same, as data (used by /study-setup)

Levels come from `progress/progress.json`: the latest attempt at each question, whether it was
recorded by the diagnostic (`quiz.py record --mode diagnostic`), practice in chat, or the CLI.
The plan therefore recalibrates itself as you study.

How it works (same idea as the Study Studio's adaptive plan):
  * Level per domain = smoothed accuracy on the latest attempts (0.5 when unknown).
  * Required minutes per domain = (lesson + flashcards + questions) × (1.6 − level),
    plus the Skilljar courses for domains whose level is below 0.5.
  * Feasible when required ≤ hours/day × days left. Otherwise it proposes: more hours a day,
    a later exam date, or a triage plan that covers the highest-value domains first.
  * Every unseen question and card is spread over the learning days; each day focuses on the
    two domains with the highest need (blueprint weight × unseen share × weakness).
  * The day before the exam is a full timed mock; the exam day is light review;
    with 5+ days left there is a 20-item checkpoint mock halfway.
The exam guide comes from the date: before 2026-12-07 the November guide applies.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE_SWITCH = date(2026, 12, 7)
WEIGHTS = {
    "dec7": {1: 18, 2: 13, 3: 21, 4: 17, 5: 16, 6: 7, 7: 8},
    "nov": {1: 17, 2: 13, 3: 19, 4: 16, 5: 14, 6: 14, 7: 7},
}
NAMES = {1: "Solution Design and Architecture", 2: "Claude Models, Prompting, and Context Engineering",
         3: "Integration", 4: "Evaluation, Testing, and Optimization", 5: "Governance, Safety, and Risk Management",
         6: "Stakeholder Communication and Lifecycle Management", 7: "Developer Productivity and Operational Enablement"}
MODULES = {1: "01_solution_design", 2: "02_models_prompting_context", 3: "03_integration", 4: "04_evaluation_testing",
           5: "05_governance_safety", 6: "06_stakeholder_lifecycle", 7: "07_devprod_enablement"}
# Skilljar courses to add when a domain is weak (see docs/study-plan.md), with rough minutes.
COURSES = {
    1: (["Deployment Architecture", "Introduction to subagents"], 90),
    2: (["Claude Platform & Model Foundations", "Claude Platform 101"], 120),
    3: (["Introduction to Model Context Protocol", "Building with the Claude API (tool use + RAG)"], 150),
    4: (["Building with the Claude API (evals)"], 60),
    5: (["AI Capabilities and Limitations", "Deployment Architecture (residency, controls)"], 60),
    6: (["Delivery Methodology"], 60),
    7: (["Claude Code 101", "Claude Code in Action"], 90),
}
LESSON_MIN, CARD_MIN, QUESTION_MIN = 45, 0.5, 2.5
EVE_MIN, DAILY_OVERHEAD_MIN, CHECKPOINT_MIN = 165, 30, 40


def load() -> tuple[list[dict], list[dict], set[str], dict]:
    qs = [q for f in sorted((ROOT / "question_bank").glob("d*.json")) for q in json.loads(f.read_text(encoding="utf-8"))]
    cp = ROOT / "flashcards" / "cards.json"
    cards = json.loads(cp.read_text(encoding="utf-8")) if cp.exists() else []
    pp = ROOT / "progress" / "progress.json"
    prog = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else {}
    # seen = cards already learned + questions already answered (any mode)
    seen = set(prog.get("cards", {})) | {h["id"] for h in prog.get("history", [])}
    latest = {}
    for h in prog.get("history", []):
        latest[h["id"]] = {"ok": bool(h.get("ok"))}
    return qs, cards, seen, {"answers": latest}


def pick_diagnostic(qs: list[dict]) -> list[str]:
    """Two questions per domain from different objectives, single-answer, medium/hard first."""
    out = []
    for d in range(1, 8):
        pool = sorted((q for q in qs if q["domain"] == d),
                      key=lambda q: (q["select"] != 1, -q.get("difficulty", 1) if q.get("difficulty", 1) < 3 else 0, q["id"]))
        chosen, objs = [], set()
        for q in pool:
            if q["objective"] not in objs:
                chosen.append(q["id"]); objs.add(q["objective"])
            if len(chosen) == 2:
                break
        out += chosen
    return out


def levels(qs: list[dict], diag: dict) -> dict[int, dict]:
    by = {d: [0, 0] for d in range(1, 8)}
    dom = {q["id"]: q["domain"] for q in qs}
    for qid, a in diag.get("answers", {}).items():
        if qid in dom:
            by[dom[qid]][1] += 1
            by[dom[qid]][0] += bool(a.get("ok"))
    return {d: {"correct": c, "asked": n, "level": round((c + 0.5) / (n + 1), 2) if n else 0.5, "measured": n > 0}
            for d, (c, n) in by.items()}


def pace(verdict: str | None) -> str | None:
    """For a learner who kept the date: the feasibility verdict at their committed hours, as a pace signal."""
    return {"feasible": "on_track", "tight": "slipping", "not_feasible": "behind"}.get(verdict or "")


def build(exam: date, hours: float | None = None, today: date | None = None) -> dict:
    today = today or date.today()
    left = (exam - today).days
    if left < 0:
        return {"error": "exam date is in the past"}
    guide = "nov" if exam < GUIDE_SWITCH else "dec7"
    w = WEIGHTS[guide]
    qs, cards, seen, diag = load()
    lv = levels(qs, diag)
    rem_q = {d: sum(1 for q in qs if q["domain"] == d and q["id"] not in seen) for d in w}
    rem_c = {d: sum(1 for c in cards if c["domain"] == d and c["id"] not in seen) for d in w}
    total_q = {d: sum(1 for q in qs if q["domain"] == d) for d in w}
    # the lesson counts as done once half the domain's questions have been answered
    lesson = {d: 0 if total_q[d] and rem_q[d] <= total_q[d] / 2 else LESSON_MIN for d in w}
    weak = [d for d in w if lv[d]["asked"] >= 2 and lv[d]["level"] < 0.5]  # one answer is not evidence

    # ---- feasibility
    eve = left - 1 if left >= 3 else -1
    learn_days = max(1, left - 1 if left >= 3 else left)
    checkpoint = learn_days // 2 if left >= 5 else -1
    per_domain = {d: round((lesson[d] + rem_c[d] * CARD_MIN + rem_q[d] * QUESTION_MIN) * (1.6 - lv[d]["level"])
                           + (COURSES[d][1] if d in weak else 0)) for d in w}
    required = sum(per_domain.values()) + (EVE_MIN if eve >= 0 else 60) + DAILY_OVERHEAD_MIN * learn_days \
        + (CHECKPOINT_MIN if checkpoint >= 0 else 0)
    feas = {"required_minutes": required, "per_domain_minutes": per_domain}
    baseline = None
    if any(v["measured"] for v in lv.values()):
        baseline = round(sum(w[d] * lv[d]["level"] for d in w) / sum(w.values()), 2)
        feas["baseline_weighted_level"] = baseline
        # how ready the learner is today, independent of the time left
        feas["readiness"] = "ready" if baseline >= 0.75 else "gaps" if baseline >= 0.55 else "not_ready"
    if hours:
        available = round(hours * 60 * max(1, left))
        ratio = required / available
        feas.update(available_minutes=available, ratio=round(ratio, 2),
                    verdict="feasible" if ratio <= 1 else "tight" if ratio <= 1.25 else "not_feasible")
        if ratio > 1:
            need_h = math.ceil(required / max(1, left) / 30) / 2
            need_days = math.ceil(required / (hours * 60))
            new_date = today + timedelta(days=need_days + 1)
            feas["options"] = {
                # keep the date anyway: the learner may refuse to move and commit to the extra effort
                "more_hours": {"hours_per_day": need_h, "total_hours": round(required / 60, 1),
                               "effort": "very_high" if need_h >= max(5, hours * 1.5) else "high",
                               "note": f"{need_h} h/day keeps {exam.isoformat()}; the plan re-checks the pace every day"},
                "move_exam": {"earliest_date": new_date.isoformat(), "days_of_study": need_days,
                              "guide_after_move": "nov" if new_date < GUIDE_SWITCH else "dec7"},
                "triage": {"covers": triage(w, lv, per_domain, available - (required - sum(per_domain.values())))},
            }
        if baseline is not None and baseline < 0.4 and left < 7:
            feas["warning"] = "Baseline below 40% with under a week left: moving the exam is strongly advised."

    # ---- day-by-day plan
    q_left, c_left = sum(rem_q.values()), sum(rem_c.values())
    days, course_done = [], set()
    for i in range(left + 1):
        d = today + timedelta(days=i)
        day = {"date": d.isoformat(), "weekday": d.strftime("%A"), "kind": "learn", "focus": [], "new_cards": 0,
               "new_questions": 0, "feynman": 0, "mock_items": 0, "tasks": [], "minutes": 0}
        if i == left:
            day.update(kind="exam", minutes=20,
                       tasks=["Skim the Study Studio's Rules & traps page (15 min)", "Clear only due cards", "No new material"])
        elif i == eve:
            day.update(kind="eve", mock_items=min(60, len(qs)), minutes=EVE_MIN,
                       tasks=[f"Full timed mock ({min(60, len(qs))} items)", "Review every missed item and its trap tag",
                              "Clear everything due", "Re-read the weakest module's decision tables"])
        else:
            days_rem = learn_days - min(i, learn_days - 1)
            nq, nc = math.ceil(q_left / days_rem), math.ceil(c_left / days_rem)
            q_left, c_left = q_left - nq, c_left - nc
            need = sorted(((w[k] * (rem_q[k] + rem_c[k] / 2) / (1 + total_q[k]) * (1.6 - lv[k]["level"]), k)
                           for k in w if rem_q[k] + rem_c[k] > 0), reverse=True)
            focus = [k for _, k in need[:2]]
            tq, tc = nq, nc
            for _, k in need:
                a = min(rem_q[k], tq); rem_q[k] -= a; tq -= a
                b = min(rem_c[k], tc); rem_c[k] -= b; tc -= b
            mock = 20 if i == checkpoint else 0
            tasks = [f"Read modules/{MODULES[k]}/README.md (decision tables + common distractors)" for k in focus]
            extra = 0
            for k in focus:
                if k in weak and k not in course_done:
                    course_done.add(k); extra += COURSES[k][1]
                    tasks.append(f"Skilljar: {' + '.join(COURSES[k][0])} (D{k} is weak)")
            tasks += [f"Learn {nc} new flashcards", f"Answer {nq} new scenario questions",
                      "Clear everything due (cards + questions)", "Explain 2 objectives from the focus domains back (Feynman)"]
            if mock:
                tasks.append("Checkpoint mock: 20 items")
            day.update(focus=focus, new_cards=nc, new_questions=nq, feynman=2, mock_items=mock, tasks=tasks,
                       minutes=round(nc * CARD_MIN + nq * QUESTION_MIN + 16 + DAILY_OVERHEAD_MIN
                                     + len(focus) * LESSON_MIN / 2 + extra + (CHECKPOINT_MIN if mock else 0)))
        days.append(day)
    plan = {"exam": exam.isoformat(), "days_left": left, "guide": guide, "weights": w, "levels": lv,
            "guide_note": ("Exam before 2026-12-07: November guide (63 items; D6 weighs 14%)." if guide == "nov"
                           else "Exam guide v1.1 (Dec 7, 2026): 70 items, 60 scored."),
            "feasibility": feas, "days": days}
    if hours:
        plan["over_budget_days"] = [x["date"] for x in days if x["minutes"] > hours * 60]
    return plan


def triage(w: dict, lv: dict, per_domain: dict, budget: float) -> list[dict]:
    """Split the time budget in proportion to exam value (weight × gap), capped at what each domain needs."""
    value = {d: w[d] * (1.1 - lv[d]["level"]) for d in w}
    alloc, open_, left = {d: 0.0 for d in w}, set(w), max(0.0, budget)
    while open_ and left > 1:
        tot = sum(value[d] for d in open_)
        spill = 0.0
        for d in list(open_):
            give = left * value[d] / tot
            room = per_domain[d] - alloc[d]
            if give >= room:
                alloc[d] = per_domain[d]; spill += give - room; open_.discard(d)
            else:
                alloc[d] += give
        left = spill
    return sorted(({"domain": d, "weight": w[d], "coverage": round(alloc[d] / per_domain[d], 2) if per_domain[d] else 1.0}
                   for d in w), key=lambda x: -x["weight"])


def to_markdown(plan: dict, hours: float | None) -> str:
    f = plan["feasibility"]
    out = [f"# Study plan · exam on {plan['exam']} ({plan['days_left']} days)", "", plan["guide_note"], ""]
    lv = plan["levels"]
    if any(v["measured"] for v in lv.values()):
        out.append("Baseline: " + " · ".join(f"D{d} {v['correct']}/{v['asked']}" for d, v in lv.items() if v["measured"]))
    out.append(f"Required ≈ {f['required_minutes'] / 60:.1f} h" + (f" · available ≈ {f['available_minutes'] / 60:.1f} h → **{f['verdict']}**" if "verdict" in f else ""))
    if "options" in f:
        o = f["options"]
        out += ["", "Options:", f"- Study {o['more_hours']['hours_per_day']} h/day and keep the date.",
                f"- Move the exam to {o['move_exam']['earliest_date']} or later (guide: {o['move_exam']['guide_after_move']}).",
                "- Triage: " + ", ".join(f"D{x['domain']} {int(x['coverage'] * 100)}%" for x in o["triage"]["covers"])]
    if f.get("warning"):
        out.append(f"\n⚠️ {f['warning']}")
    out.append("")
    for d in plan["days"]:
        warn = " ⚠️ over your daily budget" if hours and d["minutes"] > hours * 60 else ""
        focus = " · focus " + ", ".join(f"D{k} {NAMES[k]}" for k in d["focus"]) if d["focus"] else ""
        out.append(f"## {d['weekday']} {d['date']} · ≈{d['minutes']} min{focus}{warn}")
        out += [f"- [ ] {t}" for t in d["tasks"]] + [""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exam", help="exam date, YYYY-MM-DD")
    ap.add_argument("--hours", type=float, help="hours available per day (enables the feasibility verdict)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    ap.add_argument("--pick-diagnostic", action="store_true", help="print the 14 diagnostic question IDs")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.pick_diagnostic:
        print(json.dumps(pick_diagnostic(load()[0])))
        return 0
    if not a.exam:
        ap.error("--exam is required")
    plan = build(date.fromisoformat(a.exam), a.hours)
    if "error" in plan:
        print(plan["error"], file=sys.stderr)
        return 1
    print(json.dumps(plan, indent=1, ensure_ascii=False) if a.json else to_markdown(plan, a.hours))
    return 0


if __name__ == "__main__":
    sys.exit(main())
