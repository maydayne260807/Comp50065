"""Custom Hash Map implemented from scratch using Separate Chaining.

Algorithm Integration Point:
- Authentication Service (O(1) average session/token lookup & rate-limiting)
- Cache Service (O(1) key -> DoublyLinkedNode lookup inside LRUCache)
- Matchup Graph (O(1) adjacency list lookup)

Time Complexity:
- put / get / delete / contains: O(1) average, O(N) worst-case
- Dynamic rehash (when load_factor > 0.75): O(N) occasional, O(1) amortized

Space Complexity:
- O(N + M) where N is entry count and M is bucket array capacity
"""

from __future__ import annotations

from typing import Generic, Iterator, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class _HashEntry(Generic[K, V]):
    """Singly-linked bucket chain node for separate chaining."""

    __slots__ = ("key", "value", "next")

    def __init__(self, key: K, value: V, next_entry: _HashEntry[K, V] | None = None) -> None:
        self.key: K = key
        self.value: V = value
        self.next: _HashEntry[K, V] | None = next_entry


class CustomHashMap(Generic[K, V]):
    """Hash table from scratch with FNV-1a/polynomial hashing, separate chaining,
    automatic dynamic resizing, and live telemetry metrics.
    """

    def __init__(self, initial_capacity: int = 16, max_load_factor: float = 0.75) -> None:
        if initial_capacity < 4:
            initial_capacity = 4
        # Round up to next power of two for fast bitmask indexing
        cap = 1
        while cap < initial_capacity:
            cap <<= 1
        self._capacity: int = cap
        self._max_load_factor: float = max_load_factor
        self._buckets: list[_HashEntry[K, V] | None] = [None] * self._capacity
        self._size: int = 0
        self._collision_count: int = 0
        self._rehash_count: int = 0

    def _compute_hash(self, key: K) -> int:
        """Compute a deterministic 64-bit FNV-1a-inspired hash code."""
        if isinstance(key, int) and not isinstance(key, bool):
            # SplitMix64-style integer bit avalanche
            x = (key + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
            x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
            x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
            return x ^ (x >> 31)

        # FNV-1a 64-bit for strings and composite keys
        text = key if isinstance(key, str) else repr(key)
        h = 0xCBF29CE484222325
        for ch in text:
            h ^= ord(ch)
            h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
        return h

    def _bucket_index(self, key: K, capacity: int | None = None) -> int:
        cap = capacity if capacity is not None else self._capacity
        return self._compute_hash(key) & (cap - 1)

    def _rehash(self, new_capacity: int) -> None:
        """Double bucket capacity and re-insert all existing entries in O(N)."""
        new_buckets: list[_HashEntry[K, V] | None] = [None] * new_capacity
        new_collisions = 0

        for head in self._buckets:
            curr = head
            while curr is not None:
                nxt = curr.next
                idx = self._bucket_index(curr.key, new_capacity)
                if new_buckets[idx] is not None:
                    new_collisions += 1
                curr.next = new_buckets[idx]
                new_buckets[idx] = curr
                curr = nxt

        self._buckets = new_buckets
        self._capacity = new_capacity
        self._collision_count = new_collisions
        self._rehash_count += 1

    def put(self, key: K, value: V) -> None:
        """Insert or update a key-value pair in O(1) average time."""
        if (self._size + 1) / self._capacity > self._max_load_factor:
            self._rehash(self._capacity * 2)

        idx = self._bucket_index(key)
        head = self._buckets[idx]
        curr = head
        while curr is not None:
            if curr.key == key:
                curr.value = value
                return
            curr = curr.next

        if head is not None:
            self._collision_count += 1
        self._buckets[idx] = _HashEntry(key, value, head)
        self._size += 1

    def get(self, key: K, default: V | None = None) -> V | None:
        """Retrieve the value associated with key in O(1) average time."""
        idx = self._bucket_index(key)
        curr = self._buckets[idx]
        while curr is not None:
            if curr.key == key:
                return curr.value
            curr = curr.next
        return default

    def delete(self, key: K) -> bool:
        """Remove key if present and return True, else False. O(1) average."""
        idx = self._bucket_index(key)
        curr = self._buckets[idx]
        prev: _HashEntry[K, V] | None = None
        while curr is not None:
            if curr.key == key:
                if prev is None:
                    self._buckets[idx] = curr.next
                else:
                    prev.next = curr.next
                self._size -= 1
                return True
            prev = curr
            curr = curr.next
        return False

    def contains(self, key: K) -> bool:
        """Check membership in O(1) average time."""
        idx = self._bucket_index(key)
        curr = self._buckets[idx]
        while curr is not None:
            if curr.key == key:
                return True
            curr = curr.next
        return False

    def keys(self) -> list[K]:
        """Return all keys currently stored in O(N + M)."""
        result: list[K] = []
        for head in self._buckets:
            curr = head
            while curr is not None:
                result.append(curr.key)
                curr = curr.next
        return result

    def values(self) -> list[V]:
        """Return all values currently stored in O(N + M)."""
        result: list[V] = []
        for head in self._buckets:
            curr = head
            while curr is not None:
                result.append(curr.value)
                curr = curr.next
        return result

    def items(self) -> list[tuple[K, V]]:
        """Return all (key, value) pairs in O(N + M)."""
        result: list[tuple[K, V]] = []
        for head in self._buckets:
            curr = head
            while curr is not None:
                result.append((curr.key, curr.value))
                curr = curr.next
        return result

    def clear(self) -> None:
        """Remove all entries while resetting bucket state."""
        self._buckets = [None] * self._capacity
        self._size = 0
        self._collision_count = 0

    def max_chain_length(self) -> int:
        """Compute the longest collision chain across all buckets."""
        longest = 0
        for head in self._buckets:
            length = 0
            curr = head
            while curr is not None:
                length += 1
                curr = curr.next
            if length > longest:
                longest = length
        return longest

    def get_metrics(self) -> dict[str, int | float]:
        """Expose live hash table diagnostics for System Monitor UI."""
        non_empty = sum(1 for b in self._buckets if b is not None)
        return {
            "size": self._size,
            "capacity": self._capacity,
            "load_factor": round(self._size / self._capacity, 4),
            "non_empty_buckets": non_empty,
            "collision_count": self._collision_count,
            "max_chain_length": self.max_chain_length(),
            "rehash_count": self._rehash_count,
        }

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key: object) -> bool:
        return self.contains(key)  # type: ignore[arg-type]

    def __iter__(self) -> Iterator[K]:
        return iter(self.keys())
