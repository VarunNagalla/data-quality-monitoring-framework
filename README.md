# Data Quality Monitoring Framework — Healthcare Claims

**Author:** Varun Nagalla · Data Analyst | Data Engineer · Greater Chicago Area · [LinkedIn](https://www.linkedin.com/in/varunnagalla007)

[![CI](https://github.com/VarunNagalla/data-quality-monitoring-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/VarunNagalla/data-quality-monitoring-framework/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.x-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-results%20history-003B57?logo=sqlite&logoColor=white)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-blueviolet)

A small, rule-based **data-quality (DQ) monitoring framework**. Rules are written in YAML, run against every
daily batch of a claims feed, failing rows are quarantined with the rule that caught them, and every result is
kept in a history table so quality can be **trended, scored and reported** — the day-to-day work of a data
quality analyst or engineer.

> **New here?** Follow the beginner-friendly [GETTING_STARTED.md](GETTING_STARTED.md): install, clone,
> generate the data, run the checks and read the results.

> **All data is synthetic.** A seeded generator creates members and claims and then *deliberately damages* a
> few rows each day (missing ids, duplicates, bad codes, paid > billed, future dates, orphan members). No real
> patients, PHI, employer or client data is used. The numbers below are outputs of that demo, not business results.

## Results from the demo run

![Data-quality score by daily batch](assets/dq_score_trend.png)

![Failure rate by rule and batch](assets/dq_rule_heatmap.png)

![Rows failing by rule across all batches](assets/dq_rule_totals.png)

<sub>Charts are produced by `python scripts/run_demo.py` and refreshed by the [Chart images](.github/workflows/charts.yml) workflow.</sub>

The two "bad load" days (01-10 and 01-14) were injected on purpose; the score drops below the 99.5 target on
exactly those days, and the heatmap shows which rules caught them.

## How it works

```mermaid
flowchart LR
    G[generator.py<br/>synthetic daily batches<br/>+ injected defects] --> B[(data/batches/<br/>YYYY-MM-DD/*.csv)]
    R[rules/healthcare_claims.yml<br/>10 rules, 6 dimensions] --> E
    B --> E[engine.py<br/>run every rule]
    E --> Q[(data/quarantine/<br/>failing rows + rule id)]
    E --> H[(dq_results history<br/>SQLite)]
    H --> P[report.py<br/>scores, charts,<br/>scorecard.md]
```

1. **Generate** — `dqmon/generator.py` writes 14 daily folders of `members.csv` and `claims.csv`.
2. **Check** — `dqmon/engine.py` loads the YAML rules and runs each one; a check returns *which rows fail*.
3. **Quarantine** — failing rows are written to `data/quarantine/<batch>/<rule_id>.csv` for follow-up.
4. **Record** — one row per batch × rule goes to `dq_results` (`INSERT OR REPLACE`, so re-runs are idempotent).
5. **Report** — `dqmon/report.py` computes a severity-weighted score and draws the charts and scorecard.

## Rules (YAML, no code change needed to add one)

| Rule | Check | Dimension | Severity | What it protects |
|---|---|---|---|---|
| CLM_001 | `not_null` member_id | completeness | critical | Every claim belongs to a member |
| CLM_002 | `unique` claim_id | uniqueness | critical | No double counting |
| CLM_003 | `accepted_values` claim_status | validity | high | Status uses the agreed code list |
| CLM_004 | `in_range` billed_amount | validity | high | $0 – $250,000 |
| CLM_005 | `compare_columns` paid ≤ billed | consistency | high | Paid never exceeds billed |
| CLM_006 | `not_in_future` service vs received | timeliness | medium | Service happens before receipt |
| CLM_007 | `foreign_key` member_id | integrity | critical | Member exists in the member file |
| MEM_001 | `unique` member_id | uniqueness | critical | One row per member |
| MEM_002 | `regex` email | validity | low | Contact data is usable |
| MEM_003 | `accepted_values` plan_code | validity | medium | Known plans only |

Each rule has a **threshold** (the failure rate still accepted). Scores are 0–100, weighted by severity
(critical 4, high 3, medium 2, low 1).

```yaml
- id: CLM_005
  table: claims
  check: compare_columns
  column: paid_amount
  other: billed_amount
  op: "<="
  dimension: consistency
  severity: high
  threshold: 0.001
```

## How to run

```bash
git clone https://github.com/VarunNagalla/data-quality-monitoring-framework.git
cd data-quality-monitoring-framework
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/run_demo.py        # generate 14 batches, run all rules, build charts + reports/scorecard.md
pytest -q                         # 17 tests
```

Run one batch on its own:

```bash
python -m dqmon.engine --batch data/batches/2026-01-10
```

## Tests

- Each rule type has a unit test (`tests/test_rules.py`).
- A **clean** batch passes every rule with a score of 100.
- Each injected defect type is caught by exactly the rule meant to catch it, with the expected row count.
- Re-running a batch replaces its history rows instead of duplicating them.

CI runs `ruff`, the tests and the full demo on every push.

## Repository layout

```
dqmon/
  generator.py   synthetic members/claims + defect injection
  rules.py       8 check types (not_null, unique, accepted_values, in_range, regex,
                 compare_columns, not_in_future, foreign_key)
  engine.py      YAML loader, rule runner, quarantine, SQLite history, dimension scores
  report.py      weighted score, charts (assets/), reports/scorecard.md
rules/healthcare_claims.yml
scripts/run_demo.py
tests/
assets/          chart images (generated)
```

## Skills demonstrated

**Data quality** (completeness, uniqueness, validity, consistency, timeliness, referential integrity; thresholds,
severity, quarantine, trend monitoring) · **Python / pandas** · **SQL / SQLite** · **YAML configuration** ·
**pytest** · **GitHub Actions CI** · **data visualization (matplotlib)**

## Author

**Varun Nagalla** — Data Analyst | Data Engineer, Greater Chicago Area ·
[LinkedIn](https://www.linkedin.com/in/varunnagalla007) · [GitHub](https://github.com/VarunNagalla)

## License

[MIT](LICENSE)
