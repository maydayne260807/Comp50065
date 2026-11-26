"""Pure Python Data Structures and Algorithms core package.

All core data structures and algorithms required by the CourtPulse Analytics
architecture are implemented from scratch here without relying on built-in
high-level shortcuts (e.g., dict, heapq, bisect, functools.lru_cache).
"""

from backend.dsa.backtracking_scheduler import (
    BacktrackingScheduler,
    ScheduleConstraints,
    ScheduledFixture,
    ScheduleResult,
)
from backend.dsa.binary_search import DateRangeBinarySearch
from backend.dsa.doubly_linked_list import DoublyLinkedList, DoublyLinkedNode
from backend.dsa.hash_map import CustomHashMap
from backend.dsa.lru_cache import LRUCache
from backend.dsa.matchup_graph import MatchupEdge, MatchupGraph
from backend.dsa.min_max_heap import MinMaxHeap
from backend.dsa.segment_tree import StatAggregate, StatsSegmentTree, linear_range_query

__all__ = [
    "CustomHashMap",
    "DoublyLinkedNode",
    "DoublyLinkedList",
    "LRUCache",
    "DateRangeBinarySearch",
    "StatAggregate",
    "StatsSegmentTree",
    "linear_range_query",
    "MinMaxHeap",
    "MatchupEdge",
    "MatchupGraph",
    "ScheduleConstraints",
    "ScheduledFixture",
    "ScheduleResult",
    "BacktrackingScheduler",
]
