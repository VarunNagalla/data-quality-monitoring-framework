"""Synthetic daily member and claim batches with deliberately injected defects.

Each batch day gets its own mix of defects so the monitoring history shows real movement.
Everything is random but seeded, so the same command always produces the same files.

    python -m dqmon.generator --days 14 --out data/batches
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

PLANS = ["HMO", "PPO", "EPO", "HDHP"]
STATES = ["IL", "WI", "IN", "MI", "OH", "MN"]
CLAIM_TYPES = ["professional", "institutional", "pharmacy"]
STATUSES = ["paid", "denied", "pending"]


def make_members(rng: np.random.Generator, n: int) -> pd.DataFrame:
    ids = [f"M{100000 + i}" for i in range(n)]
    dob = pd.to_datetime("1940-01-01") + pd.to_timedelta(rng.integers(0, 29000, n), unit="D")
    return pd.DataFrame({
        "member_id": ids,
        "plan_code": rng.choice(PLANS, n),
        "state": rng.choice(STATES, n),
        "date_of_birth": dob.strftime("%Y-%m-%d"),
        "email": [f"member{i}@example.com" for i in range(n)],
    })


def make_claims(rng: np.random.Generator, members: pd.DataFrame, day: date, n: int, start_id: int) -> pd.DataFrame:
    billed = rng.gamma(2.0, 180.0, n).round(2)
    status = rng.choice(STATUSES, n, p=[0.8, 0.12, 0.08])
    paid = np.where(status == "paid", (billed * rng.uniform(0.4, 0.95, n)).round(2), 0.0)
    service = [day - timedelta(days=int(d)) for d in rng.integers(1, 40, n)]
    return pd.DataFrame({
        "claim_id": [f"C{start_id + i}" for i in range(n)],
        "member_id": rng.choice(members["member_id"].to_numpy(), n),
        "claim_type": rng.choice(CLAIM_TYPES, n),
        "service_date": [d.isoformat() for d in service],
        "received_date": day.isoformat(),
        "billed_amount": billed,
        "paid_amount": paid,
        "claim_status": status,
    })


DEFECTS = ("missing_member", "orphan_member", "overpaid", "bad_status", "future_service", "duplicate_id")


def inject_defects(rng: np.random.Generator, claims: pd.DataFrame, rates: dict[str, float]) -> pd.DataFrame:
    """Damage a share of rows per defect type, e.g. rates={"overpaid": 0.01}. Missing types are left clean."""
    c = claims.copy()
    n = len(c)

    def pick(kind):
        k = int(round(n * rates.get(kind, 0.0)))
        return rng.choice(n, size=k, replace=False) if k else np.array([], dtype=int)

    c.loc[pick("missing_member"), "member_id"] = None                  # completeness
    c.loc[pick("orphan_member"), "member_id"] = "M999999"              # member not in member file
    idx = pick("overpaid")
    c.loc[idx, "paid_amount"] = (c.loc[idx, "billed_amount"] * 1.5).round(2)  # paid more than billed
    c.loc[pick("bad_status"), "claim_status"] = "PAID "                # value outside the code list
    c.loc[pick("future_service"), "service_date"] = "2030-01-01"       # service after receipt
    dups = c.iloc[pick("duplicate_id")]                                # duplicate claim ids
    return pd.concat([c, dups], ignore_index=True)


def daily_rates(rng: np.random.Generator, days: int) -> list[dict[str, float]]:
    """Most days each defect is absent or rare; two "bad load" days hit several defects at once."""
    plan = []
    for i in range(days):
        rates = {d: (float(rng.uniform(0.001, 0.004)) if rng.random() < 0.35 else 0.0) for d in DEFECTS}
        if i in (5, 9):
            rates.update({"missing_member": 0.03, "orphan_member": 0.02, "overpaid": 0.015, "duplicate_id": 0.01})
        plan.append(rates)
    return plan


def generate(days: int = 14, out: str = "data/batches", seed: int = 7, members_n: int = 1500,
             claims_per_day: int = 800, start: date = date(2026, 1, 5)) -> list[Path]:
    rng = np.random.default_rng(seed)
    members = make_members(rng, members_n)
    plan = daily_rates(rng, days)
    paths = []
    for i in range(days):
        day = start + timedelta(days=i)
        folder = Path(out) / day.isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        claims = make_claims(rng, members, day, claims_per_day, start_id=1_000_000 + i * claims_per_day)
        inject_defects(rng, claims, plan[i]).to_csv(folder / "claims.csv", index=False)
        members.to_csv(folder / "members.csv", index=False)
        paths.append(folder)
    return paths


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--out", default="data/batches")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    for p in generate(a.days, a.out, a.seed):
        print("wrote", p)
