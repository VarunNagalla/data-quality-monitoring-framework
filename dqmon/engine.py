"""Run YAML-defined data-quality rules over a batch and keep the results history in SQLite.

    python -m dqmon.engine --rules rules/healthcare_claims.yml --batch data/batches/2026-01-05
"""
import argparse
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

from dqmon.rules import CHECKS

SEVERITY_WEIGHT = {"critical": 4, "high": 3, "medium": 2, "low": 1}

SCHEMA = """
CREATE TABLE IF NOT EXISTS dq_results (
    batch_date    TEXT NOT NULL,
    rule_id       TEXT NOT NULL,
    table_name    TEXT NOT NULL,
    column_name   TEXT NOT NULL,
    dimension     TEXT NOT NULL,
    severity      TEXT NOT NULL,
    rows_checked  INTEGER NOT NULL,
    rows_failed   INTEGER NOT NULL,
    failure_rate  REAL NOT NULL,
    threshold     REAL NOT NULL,
    status        TEXT NOT NULL,
    PRIMARY KEY (batch_date, rule_id)
);
"""


@dataclass
class RuleResult:
    rule_id: str
    table_name: str
    column_name: str
    dimension: str
    severity: str
    rows_checked: int
    rows_failed: int
    threshold: float

    @property
    def failure_rate(self) -> float:
        return self.rows_failed / self.rows_checked if self.rows_checked else 0.0

    @property
    def status(self) -> str:
        return "PASS" if self.failure_rate <= self.threshold else "FAIL"


def load_rules(path: str | Path) -> dict:
    with open(path) as f:
        cfg = yaml.safe_load(f)
    ids = [r["id"] for r in cfg["rules"]]
    if len(ids) != len(set(ids)):
        raise ValueError("rule ids must be unique")
    for r in cfg["rules"]:
        if r["check"] not in CHECKS:
            raise ValueError(f"{r['id']}: unknown check '{r['check']}'")
    return cfg


def load_batch(cfg: dict, batch_dir: str | Path) -> dict[str, pd.DataFrame]:
    return {name: pd.read_csv(Path(batch_dir) / file, dtype=str, keep_default_na=True)
            for name, file in cfg["tables"].items()}


def run_rules(cfg: dict, tables: dict[str, pd.DataFrame], quarantine_dir: str | Path | None = None):
    results = []
    for r in cfg["rules"]:
        df = tables[r["table"]]
        params = {k: v for k, v in r.items()
                  if k not in {"id", "table", "check", "dimension", "severity", "threshold", "description",
                               "ref_table"}}
        if "ref_table" in r:
            params["ref_df"] = tables[r["ref_table"]]
        failed = CHECKS[r["check"]](df, **params)
        res = RuleResult(r["id"], r["table"], r["column"], r["dimension"], r["severity"],
                         len(df), int(failed.sum()), float(r.get("threshold", 0.0)))
        results.append(res)
        if quarantine_dir and res.rows_failed:
            q = Path(quarantine_dir)
            q.mkdir(parents=True, exist_ok=True)
            df[failed].assign(dq_rule_id=r["id"]).to_csv(q / f"{r['id']}.csv", index=False)
    return results


def dimension_scores(results: list[RuleResult]) -> dict[str, float]:
    """Score 0-100 per dimension: share of passing rows, weighted by rule severity."""
    acc: dict[str, list[float]] = {}
    for r in results:
        w = SEVERITY_WEIGHT[r.severity]
        num, den = acc.setdefault(r.dimension, [0.0, 0.0])
        acc[r.dimension] = [num + w * (1 - r.failure_rate), den + w]
    return {d: round(100 * n / w, 2) for d, (n, w) in acc.items()}


def save_results(db_path: str | Path, batch_date: str, results: list[RuleResult]) -> None:
    with sqlite3.connect(db_path) as con:
        con.executescript(SCHEMA)
        con.executemany(
            "INSERT OR REPLACE INTO dq_results VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(batch_date, r.rule_id, r.table_name, r.column_name, r.dimension, r.severity,
              r.rows_checked, r.rows_failed, round(r.failure_rate, 6), r.threshold, r.status) for r in results])


def run_batch(rules_path: str, batch_dir: str, db_path: str = "data/dq_results.db",
              quarantine_root: str = "data/quarantine") -> list[RuleResult]:
    cfg = load_rules(rules_path)
    batch_date = Path(batch_dir).name
    results = run_rules(cfg, load_batch(cfg, batch_dir), Path(quarantine_root) / batch_date)
    save_results(db_path, batch_date, results)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rules", default="rules/healthcare_claims.yml")
    ap.add_argument("--batch", required=True)
    ap.add_argument("--db", default="data/dq_results.db")
    a = ap.parse_args()
    res = run_batch(a.rules, a.batch, a.db)
    for r in res:
        print(f"{r.rule_id:8} {r.status:4} failed {r.rows_failed:4} / {r.rows_checked:5}  ({r.dimension})")
    print("scores:", dimension_scores(res))
