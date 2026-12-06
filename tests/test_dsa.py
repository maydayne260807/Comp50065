"""Unit tests for all 5 core DSA modules in CourtPulse Analytics."""

from __future__ import annotations

import random
from datetime import date, timedelta

import pytest

from dsa.hash_map import SimpleHashMap
from dsa.lru_cache import LRUCache
from dsa.min_max_heap import MinMaxHeap
from dsa.scheduler import generate_round_robin_schedule, validate_schedule
from dsa.segment_tree import StatsSegmentTree, find_date_range, linear_range_query


def test_simple_hash_map_auth_sessions() -> None:
    hm = SimpleHashMap(capacity=8)
    hm.put("tok_1", {"username": "coach", "role": "COACH"})
    hm.put("tok_2", {"username": "admin", "role": "ADMIN"})
    assert len(hm) == 2
    assert hm.get("tok_1")["username"] == "coach"

    # Update existing token
    hm.put("tok_1", {"username": "coach", "role": "ADMIN"})
    assert len(hm) == 2
    assert hm.get("tok_1")["role"] == "ADMIN"

    # Delete token on logout
    assert hm.delete("tok_1") is True
    assert hm.get("tok_1") is None
    assert hm.delete("missing") is False


def test_lru_cache_eviction_and_hit_rate() -> None:
    cache = LRUCache(capacity=2)
    cache.put("a", 10)
    cache.put("b", 20)
    assert cache.get("a") == 10  # 'a' becomes MRU, 'b' is LRU
    evicted = cache.put("c", 30)  # evicts 'b'
    assert evicted == "b"
    assert cache.get("b") is None
    assert cache.keys_mru_to_lru() == ["c", "a"]
    assert cache.hits == 1
    assert cache.misses == 1
    assert cache.evictions == 1


def test_binary_search_and_segment_tree() -> None:
    base = date(2025, 10, 1)
    dates = [base + timedelta(days=i * 3) for i in range(6)]
    assert find_date_range(dates, date(2025, 10, 4), date(2025, 10, 13)) == (1, 4)
    assert find_date_range(dates, date(2025, 12, 1), date(2025, 12, 10)) is None

    values = [18.0, 25.0, 12.0, 34.0, 21.0, 29.0]
    tree = StatsSegmentTree(values)
    assert tree.query(1, 4) == linear_range_query(values, 1, 4)

    # Test O(log N) update
    tree.update(2, 40.0)
    values[2] = 40.0
    assert tree.query(0, 5) == linear_range_query(values, 0, 5)


def test_min_max_heap_top_and_bottom_k() -> None:
    rng = random.Random(2026)
    nums = [rng.randint(1, 100) for _ in range(50)]
    heap = MinMaxHeap(nums)
    expected = sorted(nums)

    assert heap.peek_min() == expected[0]
    assert heap.peek_max() == expected[-1]
    assert heap.get_top_k(5) == list(reversed(expected[-5:]))
    assert heap.get_bottom_k(5) == expected[:5]


def test_backtracking_scheduler_valid_round_robin() -> None:
    teams = ["SKY", "BHH", "CLB", "PAC", "DEN", "MIA"]
    result = generate_round_robin_schedule(teams, start_date=date(2026, 3, 1), rest_days=2)
    assert result["success"] is True
    fixtures = result["fixtures"]
    assert len(fixtures) == 15  # C(6, 2) = 15 games
    assert validate_schedule(fixtures) is True

    with pytest.raises(ValueError):
        generate_round_robin_schedule(["A", "B", "C"], start_date=date(2026, 3, 1))
