"""Iterative Segment Tree implemented from scratch for rolling basketball stats.

Algorithm Integration Point:
- Rolling Stats & Range Module (Range Sum, Average, Min, Max + Point Updates)

Time Complexity:
- Build: O(N)
- Range Query [L, R]: O(log N)
- Rolling Window Query (last W games): O(log N)
- Point Update (index, new_value): O(log N)
- Append new game stat: O(log N) amortized (dynamic power-of-two expansion)

Space Complexity:
- O(2 * cap) = O(N) where cap is the smallest power of two >= N
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class StatAggregate:
    """Monoid node aggregating sum, min, max, and count over a game segment."""

    total: float
    min_val: float
    max_val: float
    count: int

    @property
    def average(self) -> float:
        return round(self.total / self.count, 4) if self.count > 0 else 0.0

    @classmethod
    def empty(cls) -> StatAggregate:
        """Identity element for segment merge operations."""
        return cls(total=0.0, min_val=math.inf, max_val=-math.inf, count=0)

    @classmethod
    def from_value(cls, value: float) -> StatAggregate:
        v = float(value)
        return cls(total=v, min_val=v, max_val=v, count=1)

    @classmethod
    def merge(cls, left: StatAggregate, right: StatAggregate) -> StatAggregate:
        """Associative merge of two child segments in O(1)."""
        if left.count == 0:
            return right
        if right.count == 0:
            return left
        return cls(
            total=left.total + right.total,
            min_val=left.min_val if left.min_val <= right.min_val else right.min_val,
            max_val=left.max_val if left.max_val >= right.max_val else right.max_val,
            count=left.count + right.count,
        )


class StatsSegmentTree:
    """Iterative Segment Tree supporting O(log N) range stats and dynamic updates."""

    def __init__(self, values: Sequence[float] | None = None) -> None:
        self._size: int = 0
        self._capacity: int = 1
        self._tree: list[StatAggregate] = [StatAggregate.empty(), StatAggregate.empty()]
        self._values: list[float] = []
        if values:
            self.build(values)

    @property
    def size(self) -> int:
        return self._size

    def build(self, values: Sequence[float]) -> None:
        """Construct the Segment Tree bottom-up in O(N) time."""
        self._values = [float(v) for v in values]
        self._size = len(self._values)
        cap = 1
        while cap < max(1, self._size):
            cap <<= 1
        self._capacity = cap

        empty = StatAggregate.empty()
        tree = [empty] * (2 * cap)
        for i, val in enumerate(self._values):
            tree[cap + i] = StatAggregate.from_value(val)
        for idx in range(cap - 1, 0, -1):
            tree[idx] = StatAggregate.merge(tree[idx << 1], tree[(idx << 1) | 1])
        self._tree = tree

    def update(self, index: int, new_value: float) -> None:
        """Update a single game's metric at index and propagate upwards in O(log N)."""
        if index < 0 or index >= self._size:
            raise IndexError(f"Index {index} out of bounds for size {self._size}")
        val = float(new_value)
        self._values[index] = val
        pos = self._capacity + index
        self._tree[pos] = StatAggregate.from_value(val)
        pos >>= 1
        while pos >= 1:
            self._tree[pos] = StatAggregate.merge(
                self._tree[pos << 1], self._tree[(pos << 1) | 1]
            )
            pos >>= 1

    def append_value(self, new_value: float) -> None:
        """Append a newly played game stat in O(log N) amortized time."""
        val = float(new_value)
        if self._size >= self._capacity:
            self._values.append(val)
            self.build(self._values)
            return
        self._values.append(val)
        pos = self._capacity + self._size
        self._size += 1
        self._tree[pos] = StatAggregate.from_value(val)
        pos >>= 1
        while pos >= 1:
            self._tree[pos] = StatAggregate.merge(
                self._tree[pos << 1], self._tree[(pos << 1) | 1]
            )
            pos >>= 1

    def query_range(self, left: int, right: int) -> StatAggregate:
        """Query aggregate stats over inclusive range [left, right] in O(log N)."""
        if self._size == 0:
            raise ValueError("Cannot query an empty Segment Tree")
        if left < 0 or right >= self._size or left > right:
            raise IndexError(
                f"Invalid query range [{left}, {right}] for size {self._size}"
            )

        l_idx = self._capacity + left
        r_idx = self._capacity + right
        res_left = StatAggregate.empty()
        res_right = StatAggregate.empty()

        while l_idx <= r_idx:
            if l_idx & 1:
                res_left = StatAggregate.merge(res_left, self._tree[l_idx])
                l_idx += 1
            if not (r_idx & 1):
                res_right = StatAggregate.merge(self._tree[r_idx], res_right)
                r_idx -= 1
            l_idx >>= 1
            r_idx >>= 1

        return StatAggregate.merge(res_left, res_right)

    def query_rolling_window(self, window_size: int) -> StatAggregate:
        """Query the most recent W games in O(log N)."""
        if self._size == 0:
            raise ValueError("Cannot query an empty Segment Tree")
        if window_size < 1:
            raise ValueError("window_size must be >= 1")
        left = max(0, self._size - window_size)
        return self.query_range(left, self._size - 1)

    def raw_values(self) -> list[float]:
        """Return a shallow copy of the underlying metric series."""
        return list(self._values)


def linear_range_query(values: Sequence[float], left: int, right: int) -> StatAggregate:
    """Naive O(N) linear scan baseline for empirical benchmarking against Segment Tree."""
    if not values or left < 0 or right >= len(values) or left > right:
        raise IndexError(f"Invalid range [{left}, {right}] for size {len(values)}")
    total = 0.0
    min_val = math.inf
    max_val = -math.inf
    count = 0
    for i in range(left, right + 1):
        v = float(values[i])
        total += v
        if v < min_val:
            min_val = v
        if v > max_val:
            max_val = v
        count += 1
    return StatAggregate(total=total, min_val=min_val, max_val=max_val, count=count)
