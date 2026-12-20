# Getting started — a beginner's step-by-step guide

**Project:** Data Quality Monitoring Framework · **Author:** Varun Nagalla

This guide assumes you have never run this project before. Everything uses **synthetic (fake) data**.

---

## 1. What does this project do?

A health plan receives a new file of insurance claims every day. Some rows are always broken: a missing
member id, the same claim sent twice, a paid amount bigger than the bill. If nobody checks, those rows flow
into reports and the numbers are wrong.

This project checks every daily file automatically:

```
Step 1  generator.py   makes 14 days of fake claim files and breaks a few rows on purpose
Step 2  engine.py      runs 10 data-quality rules on each day's files
Step 3                 bad rows are copied to a "quarantine" folder, with the rule that caught them
Step 4                 every result is saved in a small SQLite database (the history)
Step 5  report.py      turns the history into a score per day, three charts and a scorecard
```

| Word | Plain meaning |
|---|---|
| **Rule** | One check, for example "claim id must be unique" |
| **Dimension** | The kind of quality a rule measures: completeness, uniqueness, validity, consistency, timeliness, integrity |
| **Threshold** | How many failing rows are still acceptable (0.001 = 0.1%) |
| **Quarantine** | A folder that holds the failing rows so someone can fix them |
| **Score** | 0–100; 100 means every row passed every rule |

## 2. Install the tools (one time)

1. **Python 3.10 or newer** — https://www.python.org/downloads/ (on Windows tick "Add Python to PATH").
2. **Git** — https://git-scm.com/downloads
3. Check both in a terminal (Command Prompt / PowerShell on Windows, Terminal on Mac):

   ```bash
   python --version
   git --version
   ```

## 3. Download (clone) the project

```bash
git clone https://github.com/VarunNagalla/data-quality-monitoring-framework.git
cd data-quality-monitoring-framework
```

No Git? On the GitHub page click **Code → Download ZIP**, unzip it and open a terminal in that folder.

## 4. Create a virtual environment and install packages

```bash
python -m venv .venv
# Mac / Linux:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

## 5. Get the data and run everything

There is nothing to download: the data is generated.

```bash
python scripts/run_demo.py
```

You will see one line per day, for example:

```
2026-01-10: 6 failed rules ['CLM_001', 'CLM_002', ...]
```

Now look at what was created:

| Path | What it is |
|---|---|
| `data/batches/2026-01-05/claims.csv` | One day's fake claims (open it in Excel) |
| `data/quarantine/2026-01-10/CLM_001.csv` | The rows rule CLM_001 rejected that day |
| `data/dq_results.db` | The results history (SQLite) |
| `reports/scorecard.md` | A readable scorecard |
| `assets/*.png` | The three charts |

## 6. Look at the results with SQL (optional)

Any SQLite tool works (for example "DB Browser for SQLite"), or Python:

```bash
python -c "import sqlite3; con = sqlite3.connect('data/dq_results.db'); print(con.execute(\"SELECT batch_date, rule_id, rows_failed, status FROM dq_results WHERE status = 'FAIL' ORDER BY batch_date\").fetchall())"
```

## 7. Add your own rule

Open `rules/healthcare_claims.yml` and add, for example:

```yaml
  - id: CLM_008
    table: claims
    check: in_range
    column: paid_amount
    min: 0
    dimension: validity
    severity: high
    threshold: 0.0
    description: Paid amount is never negative
```

Run `python scripts/run_demo.py` again: CLM_008 now appears in the history and the charts. No Python change needed.

## 8. Run the tests

```bash
pytest -q
```

17 tests check each rule type, prove a clean file scores 100, and prove each kind of broken row is caught by
the right rule.

## 9. Common problems

| Problem | Fix |
|---|---|
| `python` not found | Try `python3`, or reinstall Python with "Add to PATH" ticked |
| `No module named yaml` | The virtual environment is not active — run the `activate` command again, then `pip install -r requirements.txt` |
| `FileNotFoundError: rules/...` | Run commands from the project's top folder |
| Charts look empty | Run `python scripts/run_demo.py` first: it creates the data the charts read |

## 10. Where to go next

- Point the engine at your own CSV files: copy the YAML, change `tables:` and the rules.
- Store `dq_results` in PostgreSQL or Snowflake instead of SQLite and build a Power BI page on top.
- Schedule `run_demo.py` (cron, Azure Data Factory, Airflow) so it runs after every load.
