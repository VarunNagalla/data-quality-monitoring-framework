import sqlite3
from datetime import date

import pytest

from dqmon.engine import dimension_scores, load_rules, run_batch
from dqmon.generator import generate, inject_defects, make_claims, make_members

RULES = "rules/healthcare_claims.yml"


def test_rules_file_is_valid():
    cfg = load_rules(RULES)
    assert len(cfg["rules"]) >= 10


def test_clean_batch_passes_every_rule(tmp_path):
    import numpy as np
    rng = np.random.default_rng(1)
    members = make_members(rng, 200)
    claims = make_claims(rng, members, date(2026, 1, 5), 300, 1)
    batch = tmp_path / "2026-01-05"
    batch.mkdir()
    members.to_csv(batch / "members.csv", index=False)
    claims.to_csv(batch / "claims.csv", index=False)
    res = run_batch(RULES, str(batch), str(tmp_path / "r.db"), str(tmp_path / "q"))
    assert all(r.status == "PASS" for r in res), [r.rule_id for r in res if r.status == "FAIL"]
    assert all(v == 100.0 for v in dimension_scores(res).values())


@pytest.mark.parametrize("defect,rule", [("missing_member", "CLM_001"), ("duplicate_id", "CLM_002"),
                                         ("bad_status", "CLM_003"), ("overpaid", "CLM_005"),
                                         ("future_service", "CLM_006"), ("orphan_member", "CLM_007")])
def test_each_injected_defect_is_caught_by_its_rule(tmp_path, defect, rule):
    import numpy as np
    rng = np.random.default_rng(2)
    members = make_members(rng, 200)
    claims = inject_defects(rng, make_claims(rng, members, date(2026, 1, 5), 500, 1), {defect: 0.02})
    batch = tmp_path / "2026-01-05"
    batch.mkdir()
    members.to_csv(batch / "members.csv", index=False)
    claims.to_csv(batch / "claims.csv", index=False)
    res = {r.rule_id: r for r in run_batch(RULES, str(batch), str(tmp_path / "r.db"), str(tmp_path / "q"))}
    assert res[rule].status == "FAIL" and res[rule].rows_failed == 10
    assert (tmp_path / "q" / "2026-01-05" / f"{rule}.csv").exists()


def test_history_is_idempotent(tmp_path):
    batches = generate(days=2, out=str(tmp_path / "b"))
    db = tmp_path / "r.db"
    for _ in range(2):  # re-running the same batch replaces its rows
        for b in batches:
            run_batch(RULES, str(b), str(db), str(tmp_path / "q"))
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT COUNT(*) FROM dq_results").fetchone()[0] == 2 * len(load_rules(RULES)["rules"])
