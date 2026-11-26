"""Min-Max Heap (Double-Ended Priority Queue) implemented from scratch.

Reference:
- Atkinson, M.D., Sack, J.R., Santoro, N. and Strothotte, T. (1986)
  'Min-max heaps and generalized priority queues', Communications of the ACM,
  29(10), pp. 996-1000.

Algorithm Integration Point:
- Leaderboard & Top-K Module -> simultaneously retrieves Top-K MVP leaders and
  Bottom-K slump watch players from a single heap structure.

Time Complexity:
- build (Floyd bottom-up): O(N)
- peek_min / peek_max: O(1)
- insert / extract_min / extract_max: O(log N)
- get_top_k / get_bottom_k: O(N + K log N) non-destructive, or O(K log N) destructive

Space Complexity:
- O(N)
"""

from __future__ import annotations

from typing import Callable, Generic, Iterable, TypeVar

T = TypeVar("T")


class MinMaxHeap(Generic[T]):
    """Array-backed Min-Max Heap alternating Min levels (even) and Max levels (odd)."""

    def __init__(
        self,
        items: Iterable[T] | None = None,
        key: Callable[[T], float | int | tuple] | None = None,
    ) -> None:
        self._key: Callable[[T], float | int | tuple] = key or (lambda x: x)  # type: ignore[assignment]
        self._data: list[T] = []
        if items is not None:
            self.build(items)

    @staticmethod
    def _is_min_level(index: int) -> bool:
        """Even depths (0, 2, 4, ...) are Min levels; odd depths are Max levels."""
        depth = (index + 1).bit_length() - 1
        return (depth & 1) == 0

    def _k(self, index: int):
        return self._key(self._data[index])

    def build(self, items: Iterable[T]) -> None:
        """Build heap bottom-up in O(N) time (Floyd's algorithm)."""
        self._data = list(items)
        n = len(self._data)
        for i in range((n // 2) - 1, -1, -1):
            self._trickle_down(i)

    def insert(self, item: T) -> None:
        """Insert a new item and restore Min-Max invariant in O(log N)."""
        self._data.append(item)
        self._bubble_up(len(self._data) - 1)

    def peek_min(self) -> T:
        """Return minimum element in O(1)."""
        if not self._data:
            raise IndexError("MinMaxHeap is empty")
        return self._data[0]

    def peek_max(self) -> T:
        """Return maximum element in O(1)."""
        n = len(self._data)
        if n == 0:
            raise IndexError("MinMaxHeap is empty")
        if n == 1:
            return self._data[0]
        if n == 2:
            return self._data[1]
        return self._data[1] if self._k(1) >= self._k(2) else self._data[2]

    def extract_min(self) -> T:
        """Remove and return the minimum element in O(log N)."""
        if not self._data:
            raise IndexError("MinMaxHeap is empty")
        min_item = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            self._trickle_down_min(0)
        return min_item

    def extract_max(self) -> T:
        """Remove and return the maximum element in O(log N)."""
        n = len(self._data)
        if n == 0:
            raise IndexError("MinMaxHeap is empty")
        if n == 1:
            return self._data.pop()
        if n == 2:
            return self._data.pop()
        max_idx = 1 if self._k(1) >= self._k(2) else 2
        max_item = self._data[max_idx]
        last = self._data.pop()
        if max_idx < len(self._data):
            self._data[max_idx] = last
            self._trickle_down_max(max_idx)
        return max_item

    def _clone(self) -> MinMaxHeap[T]:
        copy = MinMaxHeap(key=self._key)
        copy._data = list(self._data)
        return copy

    def get_top_k(self, k: int) -> list[T]:
        """Return the K highest-ranked elements in descending order without mutating self."""
        if k <= 0 or not self._data:
            return []
        temp = self._clone()
        count = min(k, len(temp))
        return [temp.extract_max() for _ in range(count)]

    def get_bottom_k(self, k: int) -> list[T]:
        """Return the K lowest-ranked elements in ascending order without mutating self."""
        if k <= 0 or not self._data:
            return []
        temp = self._clone()
        count = min(k, len(temp))
        return [temp.extract_min() for _ in range(count)]

    # ------------------------------------------------------------------
    # Internal Heap Maintenance
    # ------------------------------------------------------------------
    def _trickle_down(self, index: int) -> None:
        if self._is_min_level(index):
            self._trickle_down_min(index)
        else:
            self._trickle_down_max(index)

    def _trickle_down_min(self, i: int) -> None:
        n = len(self._data)
        while (2 * i + 1) < n:
            m = self._index_of_smallest_descendant(i, n)
            is_grandchild = m >= (4 * i + 3)
            if is_grandchild:
                if self._k(m) < self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                    parent = (m - 1) // 2
                    if self._k(m) > self._k(parent):
                        self._data[m], self._data[parent] = self._data[parent], self._data[m]
                    i = m
                else:
                    break
            else:
                if self._k(m) < self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                break

    def _trickle_down_max(self, i: int) -> None:
        n = len(self._data)
        while (2 * i + 1) < n:
            m = self._index_of_largest_descendant(i, n)
            is_grandchild = m >= (4 * i + 3)
            if is_grandchild:
                if self._k(m) > self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                    parent = (m - 1) // 2
                    if self._k(m) < self._k(parent):
                        self._data[m], self._data[parent] = self._data[parent], self._data[m]
                    i = m
                else:
                    break
            else:
                if self._k(m) > self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                break

    def _index_of_smallest_descendant(self, i: int, n: int) -> int:
        left = 2 * i + 1
        best = left
        best_key = self._k(best)

        right = left + 1
        if right < n:
            rk = self._k(right)
            if rk < best_key:
                best = right
                best_key = rk

        gc_start = 4 * i + 3
        gc_end = min(n, gc_start + 4)
        for gc in range(gc_start, gc_end):
            gk = self._k(gc)
            if gk < best_key:
                best = gc
                best_key = gk
        return best

    def _index_of_largest_descendant(self, i: int, n: int) -> int:
        left = 2 * i + 1
        best = left
        best_key = self._k(best)

        right = left + 1
        if right < n:
            rk = self._k(right)
            if rk > best_key:
                best = right
                best_key = rk

        gc_start = 4 * i + 3
        gc_end = min(n, gc_start + 4)
        for gc in range(gc_start, gc_end):
            gk = self._k(gc)
            if gk > best_key:
                best = gc
                best_key = gk
        return best

    def _bubble_up(self, i: int) -> None:
        if i == 0:
            return
        parent = (i - 1) // 2
        if self._is_min_level(i):
            if self._k(i) > self._k(parent):
                self._data[i], self._data[parent] = self._data[parent], self._data[i]
                self._bubble_up_max(parent)
            else:
                self._bubble_up_min(i)
        else:
            if self._k(i) < self._k(parent):
                self._data[i], self._data[parent] = self._data[parent], self._data[i]
                self._bubble_up_min(parent)
            else:
                self._bubble_up_max(i)

    def _bubble_up_min(self, i: int) -> None:
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if self._k(i) < self._k(gp):
                self._data[i], self._data[gp] = self._data[gp], self._data[i]
                i = gp
            else:
                break

    def _bubble_up_max(self, i: int) -> None:
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if self._k(i) > self._k(gp):
                self._data[i], self._data[gp] = self._data[gp], self._data[i]
                i = gp
            else:
                break

    def validate_invariant(self) -> bool:
        """Verify that every node satisfies the Min-Max Heap ordering property."""
        n = len(self._data)
        for i in range(n):
            val = self._k(i)
            is_min = self._is_min_level(i)
            # Check all descendants via BFS subtree traversal
            stack = [2 * i + 1, 2 * i + 2]
            while stack:
                idx = stack.pop()
                if idx >= n:
                    continue
                d_val = self._k(idx)
                if is_min and val > d_val:
                    return False
                if (not is_min) and val < d_val:
                    return False
                stack.append(2 * idx + 1)
                stack.append(2 * idx + 2)
        return True

    def __len__(self) -> int:
        return len(self._data)

    def __bool__(self) -> bool:
        return bool(self._data)
