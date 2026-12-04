"""Core Pure Python Data Structures and Algorithms for CourtPulse Analytics."""

from dsa.hash_map import SimpleHashMap
from dsa.lru_cache import LRUCache
from dsa.min_max_heap import MinMaxHeap
from dsa.scheduler import generate_round_robin_schedule, validate_schedule
from dsa.segment_tree import StatsSegmentTree, find_date_range, linear_range_query

__all__ = [
    "SimpleHashMap",
    "LRUCache",
    "MinMaxHeap",
    "StatsSegmentTree",
    "find_date_range",
    "linear_range_query",
    "generate_round_robin_schedule",
    "validate_schedule",
]
