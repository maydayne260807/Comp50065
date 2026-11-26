"""Unit tests for DoublyLinkedList and LRUCache."""

from __future__ import annotations

import pytest

from backend.dsa.lru_cache import LRUCache


def test_lru_eviction_and_promotion() -> None:
    cache: LRUCache[str, str] = LRUCache(capacity=3)
    cache.put("k1", "v1")
    cache.put("k2", "v2")
    cache.put("k3", "v3")
    assert cache.mru_to_lru_keys() == ["k3", "k2", "k1"]

    # Access k1 -> becomes MRU; k2 becomes LRU
    assert cache.get("k1") == "v1"
    assert cache.mru_to_lru_keys() == ["k1", "k3", "k2"]

    # Insert k4 -> evicts k2
    evicted = cache.put("k4", "v4")
    assert evicted == "k2"
    assert cache.get("k2") is None
    assert cache.mru_to_lru_keys() == ["k4", "k1", "k3"]

    metrics = cache.get_metrics()
    assert metrics["hits"] == 1
    assert metrics["misses"] == 1
    assert metrics["evictions"] == 1
    assert metrics["hit_rate_pct"] == 50.0


def test_lru_capacity_one_and_update() -> None:
    cache: LRUCache[str, int] = LRUCache(capacity=1)
    assert cache.put("a", 1) is None
    assert cache.put("a", 2) is None
    assert cache.get("a") == 2
    assert cache.put("b", 3) == "a"
    assert cache.get("a") is None
    assert cache.get("b") == 3


def test_lru_prefix_invalidation_and_invalid_capacity() -> None:
    with pytest.raises(ValueError):
        LRUCache(capacity=0)

    cache: LRUCache[str, int] = LRUCache(capacity=10)
    cache.put("rolling:player:1:points", 25)
    cache.put("rolling:player:1:assists", 8)
    cache.put("rolling:player:2:points", 19)
    cache.put("leaderboard:points:10", 100)

    removed = cache.invalidate_prefix("rolling:player:1:")
    assert removed == 2
    assert len(cache) == 2
    assert cache.get("rolling:player:1:points") is None
    assert cache.get("rolling:player:2:points") == 19
    assert cache.get("leaderboard:points:10") == 100
