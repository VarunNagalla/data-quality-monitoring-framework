import pandas as pd

from dqmon.rules import accepted_values, compare_columns, foreign_key, in_range, not_in_future, not_null, regex, unique


def test_not_null_flags_missing_and_blank():
    df = pd.DataFrame({"a": ["x", None, " ", "y"]})
    assert not_null(df, "a").tolist() == [False, True, True, False]


def test_unique_flags_only_repeats():
    df = pd.DataFrame({"a": ["1", "2", "1", None, None]})
    assert unique(df, "a").tolist() == [False, False, True, False, False]


def test_accepted_values_ignores_nulls():
    df = pd.DataFrame({"s": ["paid", "PAID ", None]})
    assert accepted_values(df, "s", values=["paid"]).tolist() == [False, True, False]


def test_in_range_and_non_numeric():
    df = pd.DataFrame({"v": ["5", "-1", "abc", "500"]})
    assert in_range(df, "v", min=0, max=100).tolist() == [False, True, True, True]


def test_regex_email():
    df = pd.DataFrame({"e": ["a@b.com", "nope", None]})
    assert regex(df, "e", pattern=r"[^@\s]+@[^@\s]+\.[a-z]{2,}").tolist() == [False, True, False]


def test_compare_columns_paid_not_above_billed():
    df = pd.DataFrame({"paid": ["10", "30", None], "billed": ["20", "20", "5"]})
    assert compare_columns(df, "paid", other="billed").tolist() == [False, True, True]


def test_not_in_future_row_by_row():
    df = pd.DataFrame({"svc": ["2026-01-01", "2026-02-01"], "recv": ["2026-01-10", "2026-01-10"]})
    assert not_in_future(df, "svc", as_of_column="recv").tolist() == [False, True]


def test_foreign_key():
    claims = pd.DataFrame({"m": ["M1", "M9", None]})
    members = pd.DataFrame({"id": ["M1", "M2"]})
    assert foreign_key(claims, "m", ref_df=members, ref_column="id").tolist() == [False, True, False]
