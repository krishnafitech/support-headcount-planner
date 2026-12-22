"""Find support agents needed per period with Erlang C and a shrinkage gross-up."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .plan import Settings, plan_rows, read_csv

FIELDS = ["period", "tickets", "avg_handle_minutes", "load_erlangs", "agents_on_queue", "service_level",
          "avg_speed_of_answer_s", "occupancy", "agents_scheduled"]


def summary(rows: list[dict], s: Settings) -> str:
    lines = ["# Support headcount plan", "",
             f"Target: {s.service_level_target:.0%} answered within {s.answer_within_seconds:g} seconds",
             f"Hours per period: {s.hours_per_period:g}, shrinkage: {s.shrinkage_pct:g}%", ""]
    if rows:
        peak = max(rows, key=lambda r: r["agents_scheduled"])
        avg = sum(r["agents_scheduled"] for r in rows) / len(rows)
        lines += [f"Periods: {len(rows)}",
                  f"Peak scheduled agents: {peak['agents_scheduled']} in {peak['period']}",
                  f"Average scheduled agents: {avg:.1f}", ""]
    lines += ["| Period | Load | On queue | SL | Scheduled |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['period']} | {r['load_erlangs']} | {r['agents_on_queue']} | "
                     f"{r['service_level']:.1%} | {r['agents_scheduled']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="supportplan", description=__doc__)
    p.add_argument("demand", help="CSV with period, tickets, avg_handle_minutes")
    p.add_argument("--settings", help="JSON settings file")
    p.add_argument("--hours", type=float, dest="hours_per_period", help="open hours per period")
    p.add_argument("--target", type=float, dest="service_level_target", help="e.g. 0.8")
    p.add_argument("--within", type=float, dest="answer_within_seconds", help="e.g. 60")
    p.add_argument("--shrinkage", type=float, dest="shrinkage_pct", help="e.g. 30")
    p.add_argument("--out", default="out")
    a = p.parse_args(argv)

    try:
        s = Settings.load(a.settings, hours_per_period=a.hours_per_period,
                          service_level_target=a.service_level_target,
                          answer_within_seconds=a.answer_within_seconds, shrinkage_pct=a.shrinkage_pct)
        rows, errors = plan_rows(read_csv(a.demand), s)
    except (ValueError, OSError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 1
    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "headcount.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    text = summary(rows, s)
    (out / "summary.md").write_text(text, encoding="utf-8")
    for r in rows:
        print(f"{r['period']}: load {r['load_erlangs']}, on queue {r['agents_on_queue']}, "
              f"scheduled {r['agents_scheduled']}")
    print(f"{len(rows)} periods planned, {len(errors)} errors -> {out}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
