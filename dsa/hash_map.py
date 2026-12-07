from __future__ import annotations

from typing import Any


class SimpleHashMap:
    def __init__(self, capacity: int = 32) -> None:
        self.capacity = max(8, capacity)
        self._buckets: list[list[tuple[str, Any]]] = [[] for _ in range(self.capacity)]
        self._size = 0

    def _hash_index(self, key: str) -> int:
        h = 0
        for ch in key:
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def put(self, key: str, value: Any) -> None:
        idx = self._hash_index(key)
        bucket = self._buckets[idx]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key: str) -> Any | None:
        idx = self._hash_index(key)
        for k, v in self._buckets[idx]:
            if k == key:
                return v
        return None

    def delete(self, key: str) -> bool:
        idx = self._hash_index(key)
        bucket = self._buckets[idx]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket.pop(i)
                self._size -= 1
                return True
        return False

    def load_factor(self) -> float:
        return round(self._size / self.capacity, 2)

    def __len__(self) -> int:
        return self._size
