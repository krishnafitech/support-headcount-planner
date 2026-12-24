"""Erlang C in a numerically stable iterative form.

Erlang B is built up one agent at a time with B(0) = 1 and
B(n) = A * B(n-1) / (n + A * B(n-1)). This avoids large factorials and powers.
Erlang C follows from B: C = N * B / (N - A * (1 - B)).
"""
from __future__ import annotations

import math


def offered_load(tickets: float, handle_minutes: float, hours: float) -> float:
    """Traffic intensity in Erlangs: arrivals per minute times handle minutes."""
    if hours <= 0:
        raise ValueError("hours per period must be > 0")
    return tickets * handle_minutes / (hours * 60.0)


def erlang_b(agents: int, load: float) -> float:
    b = 1.0
    for n in range(1, agents + 1):
        b = load * b / (n + load * b)
    return b


def erlang_c(agents: int, load: float) -> float:
    """Probability that an arrival has to wait. 1.0 when agents <= load."""
    if load <= 0:
        return 0.0
    if agents <= load:
        return 1.0
    b = erlang_b(agents, load)
    return agents * b / (agents - load * (1 - b))


def service_level(agents: int, load: float, handle_seconds: float, target_seconds: float) -> float:
    """Share of arrivals answered within target_seconds."""
    if load <= 0:
        return 1.0
    if agents <= load:
        return 0.0
    c = erlang_c(agents, load)
    return 1.0 - c * math.exp(-(agents - load) * target_seconds / handle_seconds)


def avg_speed_of_answer(agents: int, load: float, handle_seconds: float) -> float:
    if load <= 0:
        return 0.0
    if agents <= load:
        return math.inf
    return erlang_c(agents, load) * handle_seconds / (agents - load)


def min_agents(load: float, handle_seconds: float, target_seconds: float, target_sl: float,
               max_agents: int = 10000) -> int:
    if not 0 < target_sl < 1:
        raise ValueError("service level target must be between 0 and 1")
    if load <= 0:
        return 0
    n = max(1, math.floor(load) + 1)
    while n <= max_agents:
        if service_level(n, load, handle_seconds, target_seconds) >= target_sl:
            return n
        n += 1
    raise ValueError(f"no staffing up to {max_agents} agents meets the target")
