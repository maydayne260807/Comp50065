"""Leaderboard & Top-K Module backed by custom MinMaxHeap."""

from __future__ import annotations

import time
from typing import Any

from backend.db.repositories import BasketballRepository
from backend.dsa.min_max_heap import MinMaxHeap

LEADERBOARD_METRICS = {
    "efficiency",
    "points",
    "rebounds",
    "assists",
    "steals",
    "blocks",
    "turnovers",
    "fg_pct",
    "three_pt_pct",
}


class LeaderboardService:
    """Extracts Top-K MVP leaders and Bottom-K slump watch players via MinMaxHeap."""

    def __init__(self, repository: BasketballRepository) -> None:
        self._repo = repository

    def get_leaderboard(
        self, metric: str = "efficiency", k: int = 10, position: str = "ALL"
    ) -> dict[str, Any]:
        if metric not in LEADERBOARD_METRICS:
            raise ValueError(
                f"Unsupported metric '{metric}'. Choose from: {sorted(LEADERBOARD_METRICS)}"
            )
        k = max(1, min(k, 50))
        pos = position.upper()

        players = self._repo.get_player_aggregated_metrics(position=pos)
        if not players:
            return {
                "metric": metric,
                "position": pos,
                "k": k,
                "total_players": 0,
                "top_k": [],
                "bottom_k": [],
                "timing_us": {"minmax_heap_us": 0.0, "full_sort_us": 0.0},
            }

        key_fn = lambda p: (float(p.get(metric, 0.0) or 0.0), int(p["player_id"]))

        # Custom MinMaxHeap O(N) build + O(K log N) dual extraction
        t_heap_0 = time.perf_counter()
        heap = MinMaxHeap(players, key=key_fn)
        top_k = heap.get_top_k(k)
        bottom_k = heap.get_bottom_k(k)
        heap_us = round((time.perf_counter() - t_heap_0) * 1_000_000.0, 3)

        # Full Sort O(N log N) baseline for side-by-side comparison
        t_sort_0 = time.perf_counter()
        sorted_all = sorted(players, key=key_fn)
        _ = sorted_all[:k]
        _ = list(reversed(sorted_all[-k:]))
        sort_us = round((time.perf_counter() - t_sort_0) * 1_000_000.0, 3)

        def _format_row(rank: int, row: dict[str, Any]) -> dict[str, Any]:
            return {
                "rank": rank,
                "player_id": int(row["player_id"]),
                "full_name": row["full_name"],
                "position": row["position"],
                "jersey_number": int(row["jersey_number"]),
                "team_name": row["team_name"],
                "team_abbr": row["team_abbr"],
                "games_played": int(row["games_played"]),
                "metric_value": float(row.get(metric, 0.0) or 0.0),
                "points": float(row["points"]),
                "rebounds": float(row["rebounds"]),
                "assists": float(row["assists"]),
                "efficiency": float(row["efficiency"]),
            }

        return {
            "metric": metric,
            "position": pos,
            "k": k,
            "total_players": len(players),
            "peek_max": _format_row(1, heap.peek_max()),
            "peek_min": _format_row(1, heap.peek_min()),
            "top_k": [_format_row(i + 1, r) for i, r in enumerate(top_k)],
            "bottom_k": [_format_row(i + 1, r) for i, r in enumerate(bottom_k)],
            "timing_us": {
                "minmax_heap_us": heap_us,
                "full_sort_us": sort_us,
            },
        }
