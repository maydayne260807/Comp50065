"""Binary Search utilities implemented from scratch for sorted game timelines.

Algorithm Integration Point:
- Rolling Stats & Range Module -> maps [start_date, end_date] onto sorted game
  indices [left, right] in O(log N) before querying StatsSegmentTree.

Time Complexity:
- lower_bound / upper_bound / find_date_index_range / find_milestone_index: O(log N)

Space Complexity:
- O(1) auxiliary space (iterative implementation)
"""

from __future__ import annotations

from typing import Sequence, TypeVar

T = TypeVar("T")


class DateRangeBinarySearch:
    """Iterative binary search routines for chronological basketball game logs."""

    @staticmethod
    def lower_bound(sorted_values: Sequence[T], target: T) -> int:
        """Return the smallest index i such that sorted_values[i] >= target.

        Returns len(sorted_values) if all elements are strictly less than target.
        """
        low = 0
        high = len(sorted_values)
        while low < high:
            mid = low + ((high - low) // 2)
            if sorted_values[mid] < target:  # type: ignore[operator]
                low = mid + 1
            else:
                high = mid
        return low

    @staticmethod
    def upper_bound(sorted_values: Sequence[T], target: T) -> int:
        """Return the largest index i such that sorted_values[i] <= target.

        Returns -1 if all elements are strictly greater than target.
        """
        low = 0
        high = len(sorted_values)
        while low < high:
            mid = low + ((high - low) // 2)
            if sorted_values[mid] <= target:  # type: ignore[operator]
                low = mid + 1
            else:
                high = mid
        return low - 1

    @classmethod
    def find_date_index_range(
        cls, sorted_dates: Sequence[T], start_date: T, end_date: T
    ) -> tuple[int, int] | None:
        """Map an inclusive date interval [start_date, end_date] to [left, right].

        Returns None if the sequence is empty, start_date > end_date, or no games
        fall within the requested date window.
        """
        if not sorted_dates or start_date > end_date:  # type: ignore[operator]
            return None
        left = cls.lower_bound(sorted_dates, start_date)
        right = cls.upper_bound(sorted_dates, end_date)
        if left >= len(sorted_dates) or right < 0 or left > right:
            return None
        return (left, right)

    @classmethod
    def find_milestone_index(
        cls, cumulative_values: Sequence[float], milestone: float
    ) -> int:
        """Find the first game index where cumulative stat reaches >= milestone.

        Returns -1 if the player has not yet reached the milestone.
        """
        idx = cls.lower_bound(cumulative_values, milestone)
        return idx if idx < len(cumulative_values) else -1
