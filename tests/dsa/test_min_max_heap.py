"""Unit & randomized invariant tests for MinMaxHeap."""

from __future__ import annotations

import random

import pytest

from backend.dsa.min_max_heap import MinMaxHeap


def test_min_max_heap_build_and_dual_extractions() -> None:
    rng = random.Random(2026)
    nums = [rng.randint(-500, 500) for _ in range(300)]
    heap = MinMaxHeap(nums)
    assert len(heap) == 300
    assert heap.validate_invariant() is True

    expected = sorted(nums)
    assert heap.peek_min() == expected[0]
    assert heap.peek_max() == expected[-1]

    # Non-destructive Top-K and Bottom-K
    assert heap.get_top_k(10) == list(reversed(expected[-10:]))
    assert heap.get_bottom_k(10) == expected[:10]
    assert len(heap) == 300

    # Alternating extract_min and extract_max drains the entire sorted array from both ends
    lo = 0
    hi = len(expected) - 1
    take_min = True
    while heap:
        if take_min:
            assert heap.extract_min() == expected[lo]
            lo += 1
        else:
            assert heap.extract_max() == expected[hi]
            hi -= 1
        take_min = not take_min
    assert lo > hi


def test_min_max_heap_dynamic_inserts_with_key_function() -> None:
    players = [
        {"name": "Player A", "eff": 24.5},
        {"name": "Player B", "eff": 11.2},
        {"name": "Player C", "eff": 31.8},
        {"name": "Player D", "eff": 7.4},
        {"name": "Player E", "eff": 28.0},
        {"name": "Player F", "eff": 18.6},
    ]
    heap: MinMaxHeap[dict[str, object]] = MinMaxHeap(key=lambda p: float(p["eff"]))
    for p in players:
        heap.insert(p)
        assert heap.validate_invariant() is True

    top_2 = heap.get_top_k(2)
    bot_2 = heap.get_bottom_k(2)
    assert [p["name"] for p in top_2] == ["Player C", "Player E"]
    assert [p["name"] for p in bot_2] == ["Player D", "Player B"]


def test_min_max_heap_edge_cases() -> None:
    empty: MinMaxHeap[int] = MinMaxHeap()
    with pytest.raises(IndexError):
        empty.peek_min()
    with pytest.raises(IndexError):
        empty.peek_max()
    with pytest.raises(IndexError):
        empty.extract_min()
    with pytest.raises(IndexError):
        empty.extract_max()

    empty.insert(42)
    assert empty.peek_min() == 42
    assert empty.peek_max() == 42
    assert empty.extract_max() == 42
    assert len(empty) == 0

    two = MinMaxHeap([9, 3])
    assert two.peek_min() == 3
    assert two.peek_max() == 9
    assert two.extract_max() == 9
    assert two.extract_min() == 3
