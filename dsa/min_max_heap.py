"""Min-Max Heap (Double-Ended Priority Queue) for Top-K & Bottom-K leaderboards.

Reference: Atkinson et al. (1986), Communications of the ACM.

Time Complexity:
- Build:                  O(N)
- peek_min / peek_max:    O(1)
- insert / extract:       O(log N)
- get_top_k / bottom_k:   O(N + K log N) non-destructive
Space Complexity:         O(N)
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")


class MinMaxHeap:
    """Complete binary tree alternating Min levels (even) and Max levels (odd)."""

    def __init__(self, items: Iterable[T] = (), key: Callable[[T], Any] | None = None) -> None:
        self._key = key or (lambda x: x)
        self._data: list[T] = list(items)
        # Floyd bottom-up build in O(N)
        for i in range(len(self._data) // 2 - 1, -1, -1):
            self._trickle_down(i)

    @staticmethod
    def _is_min_level(i: int) -> bool:
        depth = (i + 1).bit_length() - 1
        return depth % 2 == 0

    def _k(self, i: int):
        return self._key(self._data[i])

    def insert(self, item: T) -> None:
        """Insert item and restore heap property in O(log N)."""
        self._data.append(item)
        self._bubble_up(len(self._data) - 1)

    def peek_min(self) -> T:
        if not self._data:
            raise IndexError("Heap is empty")
        return self._data[0]

    def peek_max(self) -> T:
        n = len(self._data)
        if n == 0:
            raise IndexError("Heap is empty")
        if n == 1:
            return self._data[0]
        if n == 2:
            return self._data[1]
        return self._data[1] if self._k(1) >= self._k(2) else self._data[2]

    def extract_min(self) -> T:
        """Remove and return minimum item in O(log N)."""
        if not self._data:
            raise IndexError("Heap is empty")
        result = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            self._trickle_down_min(0)
        return result

    def extract_max(self) -> T:
        """Remove and return maximum item in O(log N)."""
        n = len(self._data)
        if n == 0:
            raise IndexError("Heap is empty")
        if n <= 2:
            return self._data.pop()
        max_idx = 1 if self._k(1) >= self._k(2) else 2
        result = self._data[max_idx]
        last = self._data.pop()
        if max_idx < len(self._data):
            self._data[max_idx] = last
            self._trickle_down_max(max_idx)
        return result

    def get_top_k(self, k: int) -> list[T]:
        """Return Top-K largest items without modifying this heap."""
        copy = MinMaxHeap(key=self._key)
        copy._data = list(self._data)
        return [copy.extract_max() for _ in range(min(k, len(copy)))]

    def get_bottom_k(self, k: int) -> list[T]:
        """Return Bottom-K smallest items without modifying this heap."""
        copy = MinMaxHeap(key=self._key)
        copy._data = list(self._data)
        return [copy.extract_min() for _ in range(min(k, len(copy)))]

    def _trickle_down(self, i: int) -> None:
        if self._is_min_level(i):
            self._trickle_down_min(i)
        else:
            self._trickle_down_max(i)

    def _descendants(self, i: int) -> list[int]:
        n = len(self._data)
        candidates = [2 * i + 1, 2 * i + 2, 4 * i + 3, 4 * i + 4, 4 * i + 5, 4 * i + 6]
        return [idx for idx in candidates if idx < n]

    def _trickle_down_min(self, i: int) -> None:
        while 2 * i + 1 < len(self._data):
            m = min(self._descendants(i), key=self._k)
            if m >= 4 * i + 3:  # Grandchild
                if self._k(m) < self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                    parent = (m - 1) // 2
                    if self._k(m) > self._k(parent):
                        self._data[m], self._data[parent] = self._data[parent], self._data[m]
                    i = m
                else:
                    break
            else:  # Direct child
                if self._k(m) < self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                break

    def _trickle_down_max(self, i: int) -> None:
        while 2 * i + 1 < len(self._data):
            m = max(self._descendants(i), key=self._k)
            if m >= 4 * i + 3:  # Grandchild
                if self._k(m) > self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                    parent = (m - 1) // 2
                    if self._k(m) < self._k(parent):
                        self._data[m], self._data[parent] = self._data[parent], self._data[m]
                    i = m
                else:
                    break
            else:  # Direct child
                if self._k(m) > self._k(i):
                    self._data[i], self._data[m] = self._data[m], self._data[i]
                break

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

    def __len__(self) -> int:
        return len(self._data)
