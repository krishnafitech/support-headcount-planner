"""Plan agents per period from a demand CSV."""
from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

from .erlang import avg_speed_of_answer, min_agents, offered_load, service_level

DEFAULTS = {"hours_per_period": 40.0, "service_level_target": 0.8, "answer_within_seconds": 60.0,
            "shrinkage_pct": 30.0, "max_agents": 10000, "peak_factor": 1.0}


@dataclass
class Settings:
    hours_per_period: float
    service_level_target: float
    answer_within_seconds: float
    shrinkage_pct: float
    max_agents: int = 10000
    peak_factor: float = 1.0

    @classmethod
    def load(cls, path: str | Path | None, **overrides) -> "Settings":
        data = dict(DEFAULTS)
        if path:
            data.update(json.loads(Path(path).read_text(encoding="utf-8")))
        data.update({k: v for k, v in overrides.items() if v is not None})
        s = cls(float(data["hours_per_period"]), float(data["service_level_target"]),
                float(data["answer_within_seconds"]), float(data["shrinkage_pct"]), int(data["max_agents"]),
                float(data["peak_factor"]))
        if not 0 <= s.shrinkage_pct < 100:
            raise ValueError("shrinkage_pct must be 0 to under 100")
        if s.peak_factor < 1:
            raise ValueError("peak_factor must be 1 or more (busiest hour divided by the average hour)")
        return s


def gross_up(agents: int, shrinkage_pct: float) -> int:
    """Agents scheduled so that, after shrinkage, enough are on the phones."""
    return math.ceil(agents / (1 - shrinkage_pct / 100.0) - 1e-9)


def plan_rows(rows: list[dict], s: Settings) -> tuple[list[dict], list[str]]:
    out: list[dict] = []
    errors: list[str] = []
    for n, r in enumerate(rows, start=2):
        period = (r.get("period") or "").strip() or f"line {n}"
        try:
            tickets = float(r["tickets"])
            aht = float(r["avg_handle_minutes"])
        except (KeyError, ValueError):
            errors.append(f"line {n} ({period}): tickets and avg_handle_minutes must be numbers")
            continue
        if tickets < 0 or aht <= 0:
            errors.append(f"line {n} ({period}): tickets must be >= 0 and avg_handle_minutes > 0")
            continue
        load = offered_load(tickets, aht, s.hours_per_period)
        hs = aht * 60
        peak_load = load * s.peak_factor
        try:
            base = min_agents(load, hs, s.answer_within_seconds, s.service_level_target, s.max_agents)
            peak = min_agents(peak_load, hs, s.answer_within_seconds, s.service_level_target, s.max_agents)
        except ValueError as e:
            errors.append(f"line {n} ({period}): {e}")
            continue
        out.append({
            "period": period,
            "tickets": round(tickets),
            "avg_handle_minutes": aht,
            "load_erlangs": round(load, 2),
            "agents_on_queue": base,
            "service_level": round(service_level(base, load, hs, s.answer_within_seconds), 3) if base else 1.0,
            "avg_speed_of_answer_s": round(avg_speed_of_answer(base, load, hs), 1) if base else 0.0,
            "occupancy": round(load / base, 3) if base else 0.0,
            "agents_scheduled": gross_up(base, s.shrinkage_pct),
            "peak_load_erlangs": round(peak_load, 2),
            # Service level in the busiest hour if only the average-based count is on the queue.
            "service_level_at_peak": round(service_level(base, peak_load, hs, s.answer_within_seconds), 3) if base else 1.0,
            "agents_on_queue_peak": peak,
            "agents_scheduled_peak": gross_up(peak, s.shrinkage_pct),
        })
    return out, errors


def read_csv(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
