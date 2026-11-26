"""LRU Cache built from scratch combining CustomHashMap + DoublyLinkedList.

Architecture Layer:
- Data Access & Storage Layer -> Cache Service (Fast Cache Lookup)

Time Complexity:
- get(key): O(1) average
- put(key, value): O(1) average (including LRU eviction)
- delete(key): O(1) average
- invalidate_prefix(prefix): O(C) where C is current cached items

Space Complexity:
- O(capacity)
"""

from __future__ import annotations

from typing import Generic, TypeVar

from backend.dsa.doubly_linked_list import DoublyLinkedList, DoublyLinkedNode
from backend.dsa.hash_map import CustomHashMap

K = TypeVar("K")
V = TypeVar("V")


class LRUCache(Generic[K, V]):
    """Least-Recently-Used (LRU) Cache with live hit/miss/eviction telemetry."""

    def __init__(self, capacity: int = 128) -> None:
        if capacity < 1:
            raise ValueError("LRU Cache capacity must be at least 1")
        self._capacity: int = capacity
        self._map: CustomHashMap[K, DoublyLinkedNode[K, V]] = CustomHashMap(
            initial_capacity=max(16, capacity * 2)
        )
        self._order: DoublyLinkedList[K, V] = DoublyLinkedList()
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def get(self, key: K) -> V | None:
        """Look up key in O(1); promotes key to MRU position on cache hit."""
        node = self._map.get(key)
        if node is None:
            self._misses += 1
            return None
        self._hits += 1
        self._order.move_to_front(node)
        return node.value

    def put(self, key: K, value: V) -> K | None:
        """Insert or update key in O(1); evicts LRU entry if over capacity.

        Returns the evicted key if an eviction occurred, otherwise None.
        """
        existing = self._map.get(key)
        if existing is not None:
            existing.value = value
            self._order.move_to_front(existing)
            return None

        evicted_key: K | None = None
        if len(self._order) >= self._capacity:
            lru_node = self._order.pop_back()
            if lru_node is not None and lru_node.key is not None:
                self._map.delete(lru_node.key)
                evicted_key = lru_node.key
                self._evictions += 1

        new_node = DoublyLinkedNode(key, value)
        self._order.add_to_front(new_node)
        self._map.put(key, new_node)
        return evicted_key

    def delete(self, key: K) -> bool:
        """Remove a specific key from the cache in O(1) average time."""
        node = self._map.get(key)
        if node is None:
            return False
        self._order.remove_node(node)
        self._map.delete(key)
        return True

    def invalidate_prefix(self, prefix: str) -> int:
        """Invalidate all string keys starting with prefix (used on DB writes)."""
        removed = 0
        for key in self._map.keys():
            if isinstance(key, str) and key.startswith(prefix):
                if self.delete(key):
                    removed += 1
        return removed

    def clear(self) -> None:
        """Flush all cached entries while keeping historical telemetry."""
        self._map.clear()
        self._order.clear()

    def reset_metrics(self) -> None:
        """Reset hit/miss/eviction counters."""
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def mru_to_lru_keys(self) -> list[K]:
        """Return ordered keys from Most Recently Used to Least Recently Used."""
        return [n.key for n in self._order.iter_nodes_mru_to_lru() if n.key is not None]

    def get_metrics(self) -> dict[str, object]:
        """Return complete telemetry for the Live Cache Monitor dashboard."""
        total_requests = self._hits + self._misses
        hit_rate = round((self._hits / total_requests) * 100.0, 2) if total_requests > 0 else 0.0
        return {
            "capacity": self._capacity,
            "size": len(self._order),
            "hits": self._hits,
            "misses": self._misses,
            "total_requests": total_requests,
            "hit_rate_pct": hit_rate,
            "evictions": self._evictions,
            "mru_to_lru_keys": [str(k) for k in self.mru_to_lru_keys()[:25]],
            "hashmap_metrics": self._map.get_metrics(),
        }

    def __len__(self) -> int:
        return len(self._order)
