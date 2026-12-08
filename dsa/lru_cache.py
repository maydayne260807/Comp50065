from __future__ import annotations

from typing import Any


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: str | None, value: Any) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None


class LRUCache:
    def __init__(self, capacity: int = 20) -> None:
        if capacity < 1:
            raise ValueError("Capacity must be at least 1")
        self.capacity = capacity
        self._map: dict[str, _Node] = {}
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head

        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _add_to_front(self, node: _Node) -> None:
        first = self._head.next
        assert first is not None
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node

    def _remove(self, node: _Node) -> None:
        assert node.prev is not None and node.next is not None
        node.prev.next = node.next
        node.next.prev = node.prev

    def get(self, key: str) -> Any | None:
        node = self._map.get(key)
        if node is None:
            self.misses += 1
            return None
        self.hits += 1
        self._remove(node)
        self._add_to_front(node)
        return node.value

    def put(self, key: str, value: Any) -> str | None:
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
        self._map.clear()
        self._head.next = self._tail
        self._tail.prev = self._head

    def keys_mru_to_lru(self) -> list[str]:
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
