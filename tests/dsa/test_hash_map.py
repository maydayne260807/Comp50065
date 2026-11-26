"""Unit tests for CustomHashMap (Separate Chaining + Dynamic Rehashing)."""

from __future__ import annotations

import pytest

from backend.dsa.hash_map import CustomHashMap


def test_basic_put_get_update_delete() -> None:
    hm: CustomHashMap[str, int] = CustomHashMap(initial_capacity=8)
    assert len(hm) == 0
    assert hm.get("missing") is None
    assert hm.get("missing", -1) == -1

    hm.put("token_a", 10)
    hm.put("token_b", 20)
    assert len(hm) == 2
    assert hm.get("token_a") == 10
    assert hm.contains("token_b") is True

    # Update existing key without growing size
    hm.put("token_a", 99)
    assert len(hm) == 2
    assert hm.get("token_a") == 99

    assert hm.delete("token_a") is True
    assert hm.delete("token_a") is False
    assert len(hm) == 1
    assert hm.get("token_a") is None


def test_dynamic_rehashing_and_load_factor() -> None:
    hm: CustomHashMap[str, int] = CustomHashMap(initial_capacity=4, max_load_factor=0.75)
    for i in range(500):
        hm.put(f"session_token_{i}", i * 3)

    assert len(hm) == 500
    metrics = hm.get_metrics()
    assert metrics["rehash_count"] >= 6
    assert metrics["load_factor"] <= 0.75

    for i in range(500):
        assert hm.get(f"session_token_{i}") == i * 3

    # Delete half and verify remaining half
    for i in range(0, 500, 2):
        assert hm.delete(f"session_token_{i}") is True
    assert len(hm) == 250
    for i in range(1, 500, 2):
        assert hm.get(f"session_token_{i}") == i * 3


def test_integer_keys_and_clear() -> None:
    hm: CustomHashMap[int, str] = CustomHashMap()
    for i in range(-50, 50):
        hm.put(i, f"val_{i}")
    assert len(hm) == 100
    assert hm.get(-42) == "val_-42"
    assert hm.get(0) == "val_0"

    hm.clear()
    assert len(hm) == 0
    assert hm.get(0) is None
    assert hm.keys() == []
