# Changelog

## 0.2.0

- New setting `peak_factor` and option `--peak-factor`: tickets in the busiest hour divided by tickets in an average hour. Default 1, which changes nothing.
- New output columns: `peak_load_erlangs`, `service_level_at_peak`, `agents_on_queue_peak`, `agents_scheduled_peak`.
- Why: the Erlang C figures were checked against a simulated queue. With even arrivals the simulated service level was within one point of the formula. With a busiest hour 1.6 times the average, the average-based staffing answered 89, 76 and 41 percent within 60 seconds at 300, 1,200 and 4,800 tickets a week, against a target of 80 percent.
- Two new tests.

## 0.1.0

- First version.
