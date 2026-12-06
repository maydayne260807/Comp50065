"""LRU Cache implemented with a Hash Map + Doubly Linked List.

Time Complexity:  O(1) for get(), put(), and LRU eviction.
Space Complexity: O(capacity).
"""

from __future__ import annotations

from typing import Any


class _Node:
    """Doubly linked list node storing a cached key-value pair."""

    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: str | None, value: Any) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None


class LRUCache:
    """Least-Recently-Used Cache using a Hash Map + Sentinel Doubly Linked List."""

    def __init__(self, capacity: int = 20) -> None:
        if capacity < 1:
            raise ValueError("Capacity must be at least 1")
        self.capacity = capacity
        self._map: dict[str, _Node] = {}
        # Sentinel head (Most Recently Used) and tail (Least Recently Used)
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head

        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _add_to_front(self, node: _Node) -> None:
        """Insert node right after head sentinel (MRU) in O(1)."""
        first = self._head.next
        assert first is not None
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node

    def _remove(self, node: _Node) -> None:
        """Unlink node from the doubly linked list in O(1)."""
        assert node.prev is not None and node.next is not None
        node.prev.next = node.next
        node.next.prev = node.prev

    def get(self, key: str) -> Any | None:
        """Return cached value and promote key to MRU in O(1), or None on miss."""
        node = self._map.get(key)
        if node is None:
            self.misses += 1
            return None
        self.hits += 1
        self._remove(node)
        self._add_to_front(node)
        return node.value

    def put(self, key: str, value: Any) -> str | None:
        """Store key-value pair in O(1); evicts LRU entry if capacity is exceeded."""
        if key in self._map:
            node = self._map[key]
            node.value = value
            self._remove(node)
            self._add_to_front(node)
            return None

        evicted_key: str | None = None
        if len(self._map) >= self.capacity:
            lru = self._tail.prev
            assert lru is not None and lru is not self._head and lru.key is not None
            self._remove(lru)
            del self._map[lru.key]
            evicted_key = lru.key
            self.evictions += 1

        new_node = _Node(key, value)
        self._add_to_front(new_node)
        self._map[key] = new_node
        return evicted_key

    def clear(self) -> None:
        """Flush all entries from the cache."""
        self._map.clear()
        self._head.next = self._tail
        self._tail.prev = self._head

    def keys_mru_to_lru(self) -> list[str]:
        """Return cache keys ordered from Most Recently Used to Least Recently Used."""
        keys: list[str] = []
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            if curr.key is not None:
                keys.append(curr.key)
            curr = curr.next
        return keys

    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return round((self.hits / total) * 100.0, 1) if total > 0 else 0.0

    def __len__(self) -> int:
        return len(self._map)
