# support-headcount-planner

Finds the minimum number of support agents needed in each period to meet a service level target, using the Erlang C queue formula, then grosses the number up for shrinkage.

It reads a CSV file you prepare and a small JSON settings file. It does not connect to any system. Standard library only.

## What it computes

For each period:

- Load in Erlangs = tickets x average handle minutes / (open hours x 60).
- Erlang C probability of waiting, built from Erlang B one agent at a time. This iterative form avoids large factorials, so it stays stable for thousands of agents.
- Service level = 1 - P(wait) x exp(-(agents - load) x target seconds / handle seconds).
- The smallest agent count that meets the target, plus service level, average speed of answer and occupancy at that count.
- Agents scheduled = agents on queue / (1 - shrinkage), rounded up. Shrinkage covers leave, training, meetings and breaks.
- With a `peak_factor` above 1 (tickets in the busiest hour divided by tickets in an average hour), the same calculation is repeated on the busiest hour's load. The output shows the service level in the busiest hour if only the average-based count is on the queue, and the agents needed for that hour. Erlang C treats the whole period as one steady rate. Checked against a simulated queue, the average-based count met the target when tickets arrived evenly and missed it badly when they did not: with a busiest hour 1.6 times the average, 20 agents planned for 4,800 tickets a week answered 41 percent within 60 seconds against a target of 80 percent.

## Install

```
pip install -e .
```

## Use

```
supportplan examples/demand.csv --settings examples/settings.json --out out
```

Writes `out/headcount.csv` and `out/summary.md`. Exits with code 1 if any row has an error.

Settings can also be given on the command line, and these override the file: `--hours 50 --target 0.8 --within 60 --shrinkage 30`.

## Input files

Demand CSV columns: `period, tickets, avg_handle_minutes`

Settings JSON keys: `hours_per_period`, `service_level_target` (0 to 1), `answer_within_seconds`, `shrinkage_pct`, optional `max_agents`, optional `peak_factor` (1 or more, default 1).

The files in `examples/` are invented sample data.

## Tests

```
pip install pytest
pytest -q
```

Tests check the iterative formula against the closed-form one and against a well-known worked case (10 Erlangs, 3 minute handle time, 80 percent in 20 seconds needs 14 agents).

## Limits

- Erlang C assumes arrivals are random and spread evenly over the open hours, no one abandons, and every agent handles every ticket type. Real queues with peaks inside a period need shorter periods.
- Email or chat tickets that wait in a queue for hours do not fit the model well. Use it for live channels.
- Shrinkage is one flat percent for every period.

## License

Copyright (c) 2026 Krishna Singh. All rights reserved.

You may read this code and run it for your own learning and evaluation. You may not redistribute it, sell it or reuse it in other software without written permission. See [LICENSE](LICENSE).
