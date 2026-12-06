"""Binary Search and Segment Tree for basketball rolling range statistics.

Time Complexity:
- Binary Search (find_date_range): O(log N)
- Segment Tree build:              O(N)
- Segment Tree range query [L, R]: O(log N)
- Segment Tree point update:       O(log N)
Space Complexity:                  O(N)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


def lower_bound(sorted_values: Sequence, target) -> int:
    """Binary search for first index where sorted_values[i] >= target. O(log N)."""
    low, high = 0, len(sorted_values)
    while low < high:
        mid = (low + high) // 2
        if sorted_values[mid] < target:
            low = mid + 1
        else:
            high = mid
    return low


def upper_bound(sorted_values: Sequence, target) -> int:
    """Binary search for last index where sorted_values[i] <= target. O(log N)."""
    low, high = 0, len(sorted_values)
    while low < high:
        mid = (low + high) // 2
        if sorted_values[mid] <= target:
            low = mid + 1
        else:
            high = mid
    return low - 1


def find_date_range(sorted_dates: Sequence, start_date, end_date) -> tuple[int, int] | None:
    """Map an inclusive date range [start_date, end_date] to array indices [L, R]."""
    if not sorted_dates or start_date > end_date:
        return None
    left = lower_bound(sorted_dates, start_date)
    right = upper_bound(sorted_dates, end_date)
    if left >= len(sorted_dates) or right < 0 or left > right:
        return None
    return (left, right)


@dataclass(frozen=True)
class StatSummary:
    """Aggregated statistics over a range of basketball games."""

    total: float
    min_val: float
    max_val: float
    count: int

    @property
    def average(self) -> float:
        return round(self.total / self.count, 2) if self.count > 0 else 0.0

    @classmethod
    def empty(cls) -> StatSummary:
        return cls(total=0.0, min_val=math.inf, max_val=-math.inf, count=0)

    @classmethod
    def merge(cls, a: StatSummary, b: StatSummary) -> StatSummary:
        if a.count == 0:
            return b
        if b.count == 0:
            return a
        return cls(
            total=a.total + b.total,
            min_val=min(a.min_val, b.min_val),
            max_val=max(a.max_val, b.max_val),
            count=a.count + b.count,
        )


class StatsSegmentTree:
    """Iterative Segment Tree supporting O(log N) range sum/avg/min/max & updates."""

    def __init__(self, values: Sequence[float]) -> None:
        self.n = len(values)
        cap = 1
        while cap < max(1, self.n):
            cap *= 2
        self._cap = cap
        self._tree = [StatSummary.empty()] * (2 * cap)

        # Build bottom-up in O(N)
        for i, v in enumerate(values):
            val = float(v)
            self._tree[cap + i] = StatSummary(total=val, min_val=val, max_val=val, count=1)
        for i in range(cap - 1, 0, -1):
            self._tree[i] = StatSummary.merge(self._tree[2 * i], self._tree[2 * i + 1])

    def update(self, index: int, new_value: float) -> None:
        """Update a single game stat at index in O(log N)."""
        if index < 0 or index >= self.n:
            raise IndexError("Index out of range")
        pos = self._cap + index
        val = float(new_value)
        self._tree[pos] = StatSummary(total=val, min_val=val, max_val=val, count=1)
        pos //= 2
        while pos >= 1:
            self._tree[pos] = StatSummary.merge(self._tree[2 * pos], self._tree[2 * pos + 1])
            pos //= 2

    def query(self, left: int, right: int) -> StatSummary:
        """Query sum, average, min, and max over inclusive [left, right] in O(log N)."""
        if self.n == 0 or left < 0 or right >= self.n or left > right:
            raise IndexError("Invalid query range")
        l = self._cap + left
        r = self._cap + right
        res_left = StatSummary.empty()
        res_right = StatSummary.empty()
        while l <= r:
            if l % 2 == 1:
                res_left = StatSummary.merge(res_left, self._tree[l])
                l += 1
            if r % 2 == 0:
                res_right = StatSummary.merge(self._tree[r], res_right)
                r -= 1
            l //= 2
            r //= 2
        return StatSummary.merge(res_left, res_right)


def linear_range_query(values: Sequence[float], left: int, right: int) -> StatSummary:
    """Naive O(N) linear scan baseline used for complexity comparison."""
    total = 0.0
    min_v = math.inf
    max_v = -math.inf
    for i in range(left, right + 1):
        v = float(values[i])
        total += v
        if v < min_v:
            min_v = v
        if v > max_v:
            max_v = v
    return StatSummary(total=total, min_val=min_v, max_val=max_v, count=right - left + 1)
