"""Empirical Benchmark Service comparing custom DSA implementations against naive baselines.

Produces structured quantitative measurements for:
1. Segment Tree O(log N) vs. Linear Scan O(N) over repeated range queries
2. Min-Max Heap O(N + K log N) vs. Full Sort O(N log N) for dual Top-K & Bottom-K
3. Pruned Backtracking (MRV + Forward Checking) vs. Naive Backtracking on tight schedules
4. LRU Cache O(1) Hit vs. Simulated Uncached Re-computation / Direct Query
"""

from __future__ import annotations

import random
import time
from datetime import date
from typing import Any

from backend.dsa.backtracking_scheduler import (
    BacktrackingScheduler,
    ScheduleConstraints,
    TeamSpec,
)
from backend.dsa.lru_cache import LRUCache
from backend.dsa.min_max_heap import MinMaxHeap
from backend.dsa.segment_tree import StatsSegmentTree, linear_range_query


class BenchmarkService:
    """Runs reproducible empirical performance benchmarks for COMP50065 evaluation."""

    def run_segment_tree_vs_linear(
        self, sizes: list[int] | None = None, queries_per_size: int = 300
    ) -> list[dict[str, Any]]:
        sizes = sizes or [100, 500, 2_000, 10_000, 50_000]
        rng = random.Random(2026)
        rows: list[dict[str, Any]] = []

        for n in sizes:
            data = [float(rng.randint(2, 48)) for _ in range(n)]
            queries = []
            for _ in range(queries_per_size):
                l = rng.randint(0, n // 3)
                r = rng.randint((2 * n) // 3, n - 1)
                queries.append((l, r))

            t_build_0 = time.perf_counter()
            tree = StatsSegmentTree(data)
            build_ms = (time.perf_counter() - t_build_0) * 1000.0

            t_seg_0 = time.perf_counter()
            for l, r in queries:
                tree.query_range(l, r)
            seg_total_ms = (time.perf_counter() - t_seg_0) * 1000.0

            t_lin_0 = time.perf_counter()
            for l, r in queries:
                linear_range_query(data, l, r)
            lin_total_ms = (time.perf_counter() - t_lin_0) * 1000.0

            speedup = round(lin_total_ms / seg_total_ms, 2) if seg_total_ms > 0 else 0.0
            rows.append(
                {
                    "n": n,
                    "queries": queries_per_size,
                    "build_ms": round(build_ms, 3),
                    "segment_tree_ms": round(seg_total_ms, 3),
                    "linear_scan_ms": round(lin_total_ms, 3),
                    "speedup_x": speedup,
                }
            )
        return rows

    def run_minmax_heap_vs_sort(
        self, sizes: list[int] | None = None, k: int = 10
    ) -> list[dict[str, Any]]:
        sizes = sizes or [200, 1_000, 5_000, 20_000, 50_000]
        rng = random.Random(2026)
        rows: list[dict[str, Any]] = []

        for n in sizes:
            players = [(i, round(rng.uniform(4.0, 38.0), 2)) for i in range(n)]

            # Measure Min-Max Heap build + dual Top-K & Bottom-K extraction
            t_heap_0 = time.perf_counter()
            heap = MinMaxHeap(players, key=lambda item: item[1])
            _top = heap.get_top_k(k)
            _bot = heap.get_bottom_k(k)
            heap_ms = (time.perf_counter() - t_heap_0) * 1000.0

            # Measure pure query latency on an already-maintained heap (10 repeated queries)
            t_hq_0 = time.perf_counter()
            for _ in range(10):
                heap.get_top_k(k)
                heap.get_bottom_k(k)
            heap_query_avg_ms = ((time.perf_counter() - t_hq_0) * 1000.0) / 10.0

            # Measure Full Sort baseline (averaged over 5 runs for stability)
            t_sort_0 = time.perf_counter()
            for _ in range(5):
                sorted_p = sorted(players, key=lambda item: item[1])
                _s_bot = sorted_p[:k]
                _s_top = list(reversed(sorted_p[-k:]))
            sort_avg_ms = ((time.perf_counter() - t_sort_0) * 1000.0) / 5.0

            rows.append(
                {
                    "n": n,
                    "k": k,
                    "heap_build_and_query_ms": round(heap_ms, 3),
                    "heap_query_only_ms": round(heap_query_avg_ms, 3),
                    "full_sort_ms": round(sort_avg_ms, 3),
                }
            )
        return rows

    def run_backtracking_pruning_comparison(
        self, team_counts: list[int] | None = None
    ) -> list[dict[str, Any]]:
        team_counts = team_counts or [4, 6, 8]
        scheduler = BacktrackingScheduler()
        rows: list[dict[str, Any]] = []

        for count in team_counts:
            teams = [
                TeamSpec(
                    team_id=i,
                    name=f"Team {i}",
                    abbreviation=f"T{i}",
                    home_arena_id=100 + i,
                )
                for i in range(1, count + 1)
            ]
            # Use tight horizon to expose dead-ends early
            min_rounds = count - 1 if count % 2 == 0 else count
            tight_horizon = (min_rounds - 1) * 2 + 2

            pruned = scheduler.generate(
                ScheduleConstraints(
                    teams=teams,
                    start_date=date(2026, 3, 1),
                    double_round_robin=False,
                    min_rest_days=1,
                    max_consecutive_home_away=2,
                    horizon_days=tight_horizon,
                    use_pruning=True,
                    max_nodes=25_000,
                )
            )
            naive = scheduler.generate(
                ScheduleConstraints(
                    teams=teams,
                    start_date=date(2026, 3, 1),
                    double_round_robin=False,
                    min_rest_days=1,
                    max_consecutive_home_away=2,
                    horizon_days=tight_horizon,
                    use_pruning=False,
                    max_nodes=25_000,
                )
            )
            rows.append(
                {
                    "teams": count,
                    "horizon_days": tight_horizon,
                    "pruned_success": pruned.success,
                    "pruned_nodes": pruned.nodes_explored,
                    "branches_pruned": pruned.branches_pruned,
                    "pruned_ms": pruned.elapsed_ms,
                    "naive_success": naive.success,
                    "naive_nodes": naive.nodes_explored,
                    "naive_ms": naive.elapsed_ms,
                }
            )
        return rows

    def run_lru_cache_benchmark(self, workload_size: int = 2_000) -> dict[str, Any]:
        rng = random.Random(2026)
        # Zipf-like hot-key workload: 80% of requests target 20 popular players
        hot_keys = [f"rolling:player:{i}:points" for i in range(1, 21)]
        cold_keys = [f"rolling:player:{i}:points" for i in range(21, 145)]
        series_sample = [float(rng.randint(5, 42)) for _ in range(100)]

        cache: LRUCache[str, float] = LRUCache(capacity=64)
        request_keys = [
            rng.choice(hot_keys) if rng.random() < 0.8 else rng.choice(cold_keys)
            for _ in range(workload_size)
        ]

        t_cached_0 = time.perf_counter()
        for key in request_keys:
            val = cache.get(key)
            if val is None:
                val = linear_range_query(series_sample, 0, len(series_sample) - 1).average
                cache.put(key, val)
        cached_ms = (time.perf_counter() - t_cached_0) * 1000.0

        t_uncached_0 = time.perf_counter()
        for _ in request_keys:
            _ = linear_range_query(series_sample, 0, len(series_sample) - 1).average
        uncached_ms = (time.perf_counter() - t_uncached_0) * 1000.0

        metrics = cache.get_metrics()
        return {
            "workload_size": workload_size,
            "cache_capacity": 64,
            "cached_total_ms": round(cached_ms, 3),
            "uncached_total_ms": round(uncached_ms, 3),
            "speedup_x": round(uncached_ms / cached_ms, 2) if cached_ms > 0 else 0.0,
            "hit_rate_pct": metrics["hit_rate_pct"],
            "hits": metrics["hits"],
            "misses": metrics["misses"],
            "evictions": metrics["evictions"],
        }

    def run_all(self, quick: bool = False) -> dict[str, Any]:
        if quick:
            return {
                "segment_tree_vs_linear": self.run_segment_tree_vs_linear(
                    sizes=[100, 500, 2_000, 10_000], queries_per_size=150
                ),
                "minmax_heap_vs_sort": self.run_minmax_heap_vs_sort(
                    sizes=[200, 1_000, 5_000, 20_000], k=10
                ),
                "backtracking_pruning": self.run_backtracking_pruning_comparison(
                    team_counts=[4, 6, 8]
                ),
                "lru_cache": self.run_lru_cache_benchmark(workload_size=1_000),
            }
        return {
            "segment_tree_vs_linear": self.run_segment_tree_vs_linear(),
            "minmax_heap_vs_sort": self.run_minmax_heap_vs_sort(),
            "backtracking_pruning": self.run_backtracking_pruning_comparison(),
            "lru_cache": self.run_lru_cache_benchmark(),
        }
