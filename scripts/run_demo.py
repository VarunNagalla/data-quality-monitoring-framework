"""End-to-end demo: generate 14 synthetic daily batches, run every rule on each, build the scorecard.

    python scripts/run_demo.py
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dqmon.engine import dimension_scores, run_batch  # noqa: E402
from dqmon.generator import generate  # noqa: E402
from dqmon.report import build  # noqa: E402

if __name__ == "__main__":
    shutil.rmtree("data", ignore_errors=True)
    for batch in generate(days=14, out="data/batches"):
        res = run_batch("rules/healthcare_claims.yml", str(batch))
        failed = [r.rule_id for r in res if r.status == "FAIL"]
        overall = dimension_scores(res)
        print(f"{batch.name}: {len(failed)} failed rules {failed}  scores {overall}")
    build("data/dq_results.db", "assets")
