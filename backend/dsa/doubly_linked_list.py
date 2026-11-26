"""Doubly Linked List with sentinel head/tail nodes for O(1) LRU operations.

Time Complexity:
- add_to_front / remove_node / move_to_front / pop_back: O(1)
- iter_nodes_mru_to_lru: O(N)

Space Complexity:
- O(N) where N is the number of nodes in the list.
"""

from __future__ import annotations

from typing import Generic, Iterator, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class DoublyLinkedNode(Generic[K, V]):
    """Node holding a cache key, value, and bidirectional links."""

    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: K | None, value: V | None) -> None:
        self.key: K | None = key
        self.value: V | None = value
        self.prev: DoublyLinkedNode[K, V] | None = None
        self.next: DoublyLinkedNode[K, V] | None = None


class DoublyLinkedList(Generic[K, V]):
    """Sentinel-bounded Doubly Linked List supporting branchless O(1) eviction."""

    def __init__(self) -> None:
        self._head: DoublyLinkedNode[K, V] = DoublyLinkedNode(None, None)
        self._tail: DoublyLinkedNode[K, V] = DoublyLinkedNode(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size: int = 0

    def add_to_front(self, node: DoublyLinkedNode[K, V]) -> None:
        """Insert node immediately after head sentinel (MRU position) in O(1)."""
        first = self._head.next
        assert first is not None
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node
        self._size += 1

    def remove_node(self, node: DoublyLinkedNode[K, V]) -> None:
        """Detach an existing node from the list in O(1)."""
        prev_node = node.prev
        next_node = node.next
        if prev_node is None or next_node is None:
            return
        prev_node.next = next_node
        next_node.prev = prev_node
        node.prev = None
        node.next = None
        self._size -= 1

    def move_to_front(self, node: DoublyLinkedNode[K, V]) -> None:
        """Promote an existing node to the MRU front in O(1)."""
        self.remove_node(node)
        self.add_to_front(node)

    def pop_back(self) -> DoublyLinkedNode[K, V] | None:
        """Remove and return the least recently used node (before tail) in O(1)."""
        if self._size == 0:
            return None
        lru_node = self._tail.prev
        assert lru_node is not None and lru_node is not self._head
        self.remove_node(lru_node)
        return lru_node

    def iter_nodes_mru_to_lru(self) -> Iterator[DoublyLinkedNode[K, V]]:
        """Yield nodes in order from Most Recently Used to Least Recently Used."""
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            yield curr
            curr = curr.next

    def clear(self) -> None:
        """Reset the list to empty state in O(1)."""
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0

    def __len__(self) -> int:
        return self._size
