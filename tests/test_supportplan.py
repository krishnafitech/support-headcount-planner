import csv
import math
from pathlib import Path

import pytest

from supportplan.cli import main
from supportplan.erlang import erlang_b, erlang_c, min_agents, offered_load, service_level
from supportplan.plan import Settings, gross_up, plan_rows

EX = Path(__file__).resolve().parents[1] / "examples"


def erlang_c_closed_form(n, a):
    top = a ** n / math.factorial(n) * n / (n - a)
    bottom = sum(a ** k / math.factorial(k) for k in range(n)) + top
    return top / bottom


def test_iterative_matches_closed_form():
    for n, a in [(3, 2.0), (10, 8.5), (25, 20.0)]:
        assert erlang_c(n, a) == pytest.approx(erlang_c_closed_form(n, a), rel=1e-9)


def test_known_textbook_case():
    # 100 calls per 30 minutes, 3 minute handle time, 20 second target: 10 Erlangs, 14 agents
    load = offered_load(100, 3, 0.5)
    assert load == pytest.approx(10.0)
    assert min_agents(load, 180, 20, 0.8) == 14
    assert service_level(13, load, 180, 20) == pytest.approx(0.7956, abs=1e-3)
    assert service_level(14, load, 180, 20) == pytest.approx(0.8884, abs=1e-3)


def test_stable_for_large_loads():
    b = erlang_b(2000, 1900.0)
    assert 0 < b < 1
    n = min_agents(1900.0, 300, 60, 0.8)
    assert 1900 < n < 2000


def test_edge_cases():
    assert erlang_c(5, 5.0) == 1.0
    assert service_level(4, 5.0, 300, 60) == 0.0
    assert min_agents(0.0, 300, 60, 0.8) == 0
    with pytest.raises(ValueError):
        min_agents(5.0, 300, 60, 1.0)


def test_gross_up():
    assert gross_up(14, 30) == 20
    assert gross_up(10, 0) == 10
    assert gross_up(7, 30) == 10


def test_more_demand_never_needs_fewer_agents():
    s = Settings(40, 0.8, 60, 30)
    rows = [{"period": str(t), "tickets": str(t), "avg_handle_minutes": "6"} for t in range(100, 3000, 150)]
    planned, errors = plan_rows(rows, s)
    agents = [r["agents_on_queue"] for r in planned]
    assert not errors and agents == sorted(agents)


def test_peak_factor_default_changes_nothing_and_peak_needs_more_agents():
    rows = [{"period": "W1", "tickets": "4800", "avg_handle_minutes": "8"}]
    flat, _ = plan_rows(rows, Settings(40, 0.8, 60, 30))
    assert flat[0]["agents_on_queue"] == flat[0]["agents_on_queue_peak"] == 20
    assert flat[0]["service_level_at_peak"] == flat[0]["service_level"]
    peak, _ = plan_rows(rows, Settings(40, 0.8, 60, 30, peak_factor=1.6))
    assert peak[0]["agents_on_queue"] == 20            # the average-based count is unchanged
    assert peak[0]["peak_load_erlangs"] == 25.6
    assert peak[0]["service_level_at_peak"] == 0.0     # 20 agents cannot carry 25.6 Erlangs
    assert peak[0]["agents_on_queue_peak"] == 30 and peak[0]["agents_scheduled_peak"] == 43


def test_peak_factor_below_one_is_rejected():
    with pytest.raises(ValueError):
        Settings.load(None, peak_factor=0.8)


def test_bad_rows_are_reported():
    s = Settings(40, 0.8, 60, 30)
    planned, errors = plan_rows([{"period": "x", "tickets": "abc", "avg_handle_minutes": "5"},
                                 {"period": "y", "tickets": "10", "avg_handle_minutes": "0"}], s)
    assert not planned and len(errors) == 2


def test_example_end_to_end(tmp_path):
    rc = main([str(EX / "demand.csv"), "--settings", str(EX / "settings.json"), "--out", str(tmp_path)])
    assert rc == 0
    rows = list(csv.DictReader(open(tmp_path / "headcount.csv")))
    assert len(rows) == 8
    for r in rows:
        assert float(r["service_level"]) >= 0.8
        assert int(r["agents_scheduled"]) >= int(r["agents_on_queue"])
    assert "Peak scheduled agents" in (tmp_path / "summary.md").read_text()
