"""Data-quality rule types. Each check returns a boolean Series: True means the row FAILS."""
from datetime import date

import pandas as pd

DIMENSIONS = ("completeness", "uniqueness", "validity", "consistency", "timeliness", "integrity")


def not_null(df: pd.DataFrame, column: str, **_) -> pd.Series:
    return df[column].isna() | (df[column].astype("string").str.strip() == "")


def unique(df: pd.DataFrame, column: str, **_) -> pd.Series:
    return df[column].duplicated(keep="first") & df[column].notna()


def accepted_values(df: pd.DataFrame, column: str, values: list, **_) -> pd.Series:
    return df[column].notna() & ~df[column].isin(values)


def in_range(df: pd.DataFrame, column: str, min=None, max=None, **_) -> pd.Series:  # noqa: A002
    s = pd.to_numeric(df[column], errors="coerce")
    bad = s.isna() & df[column].notna()
    if min is not None:
        bad |= s < min
    if max is not None:
        bad |= s > max
    return bad


def regex(df: pd.DataFrame, column: str, pattern: str, **_) -> pd.Series:
    s = df[column].astype("string")
    return s.notna() & ~s.str.fullmatch(pattern).fillna(False)


def compare_columns(df: pd.DataFrame, column: str, other: str, op: str = "<=", **_) -> pd.Series:
    a, b = pd.to_numeric(df[column], errors="coerce"), pd.to_numeric(df[other], errors="coerce")
    ok = {"<=": a <= b, "<": a < b, ">=": a >= b, ">": a > b, "==": a == b}[op]
    return ~ok.fillna(False)


def not_in_future(df: pd.DataFrame, column: str, as_of: str | None = None,
                  as_of_column: str | None = None, **_) -> pd.Series:
    """Fails rows dated after `as_of_column` (row by row), or after `as_of` / today."""
    if as_of_column:
        ref = pd.to_datetime(df[as_of_column], errors="coerce")
    else:
        ref = pd.Timestamp(as_of or date.today().isoformat())
    d = pd.to_datetime(df[column], errors="coerce")
    return d.isna() | (d > ref)


def foreign_key(df: pd.DataFrame, column: str, ref_df: pd.DataFrame, ref_column: str, **_) -> pd.Series:
    return df[column].notna() & ~df[column].isin(ref_df[ref_column])


CHECKS = {
    "not_null": not_null,
    "unique": unique,
    "accepted_values": accepted_values,
    "in_range": in_range,
    "regex": regex,
    "compare_columns": compare_columns,
    "not_in_future": not_in_future,
    "foreign_key": foreign_key,
}
