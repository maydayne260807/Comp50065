"""Unit & randomized property tests for DateRangeBinarySearch and StatsSegmentTree."""

from __future__ import annotations

import random
from datetime import date, timedelta

import pytest

from backend.dsa.binary_search import DateRangeBinarySearch
from backend.dsa.segment_tree import StatsSegmentTree, linear_range_query


def test_binary_search_date_ranges_and_milestones() -> None:
    base = date(2025, 10, 1)
    dates = [base + timedelta(days=i * 3) for i in range(10)]
    # dates = Oct 1, 4, 7, 10, 13, 16, 19, 22, 25, 28

    assert DateRangeBinarySearch.find_date_index_range(dates, date(2025, 10, 5), date(2025, 10, 18)) == (2, 5)
    assert DateRangeBinarySearch.find_date_index_range(dates, date(2025, 10, 1), date(2025, 10, 28)) == (0, 9)
    assert DateRangeBinarySearch.find_date_index_range(dates, date(2025, 9, 1), date(2025, 9, 30)) is None
    assert DateRangeBinarySearch.find_date_index_range(dates, date(2025, 11, 1), date(2025, 11, 10)) is None
    assert DateRangeBinarySearch.find_date_index_range(dates, date(2025, 10, 20), date(2025, 10, 5)) is None

    cumulative_pts = [20.0, 45.0, 62.0, 98.0, 120.0]
    assert DateRangeBinarySearch.find_milestone_index(cumulative_pts, 50.0) == 2
    assert DateRangeBinarySearch.find_milestone_index(cumulative_pts, 120.0) == 4
    assert DateRangeBinarySearch.find_milestone_index(cumulative_pts, 150.0) == -1


def test_segment_tree_matches_linear_scan_under_random_ops() -> None:
    rng = random.Random(42)
    values = [float(rng.randint(0, 55)) for _ in range(120)]
    tree = StatsSegmentTree(values)

    for _ in range(300):
        op = rng.random()
        if op < 0.65:
            left = rng.randint(0, len(values) - 1)
            right = rng.randint(left, len(values) - 1)
            seg_res = tree.query_range(left, right)
            lin_res = linear_range_query(values, left, right)
            assert seg_res.count == lin_res.count
            assert pytest.approx(seg_res.total, rel=1e-9) == lin_res.total
            assert pytest.approx(seg_res.min_val, rel=1e-9) == lin_res.min_val
            assert pytest.approx(seg_res.max_val, rel=1e-9) == lin_res.max_val
            assert pytest.approx(seg_res.average, rel=1e-6) == lin_res.average
        elif op < 0.85:
            idx = rng.randint(0, len(values) - 1)
            new_val = float(rng.randint(0, 60))
            values[idx] = new_val
            tree.update(idx, new_val)
        else:
            new_val = float(rng.randint(0, 60))
            values.append(new_val)
            tree.append_value(new_val)

    # Check rolling window helper
    win = tree.query_rolling_window(5)
    expected = linear_range_query(values, len(values) - 5, len(values) - 1)
    assert win == expected


def test_segment_tree_edge_cases() -> None:
    empty_tree = StatsSegmentTree()
    with pytest.raises(ValueError):
        empty_tree.query_range(0, 0)

    empty_tree.append_value(32.5)
    res = empty_tree.query_range(0, 0)
    assert res.total == 32.5
    assert res.min_val == 32.5
    assert res.max_val == 32.5
    assert res.average == 32.5

    with pytest.raises(IndexError):
        empty_tree.update(5, 10.0)
