"""Rolling Stats & Range Module backed by StatsSegmentTree and DateRangeBinarySearch."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date
from typing import Any

from backend.db.repositories import BasketballRepository
from backend.dsa.binary_search import DateRangeBinarySearch
from backend.dsa.hash_map import CustomHashMap
from backend.dsa.segment_tree import StatsSegmentTree, linear_range_query

SUPPORTED_METRICS = {
    "points",
    "rebounds",
    "assists",
    "steals",
    "blocks",
    "turnovers",
    "efficiency",
    "fg_pct",
    "three_pt_pct",
    "minutes_played",
}


@dataclass
class _PlayerSeriesIndex:
    """In-memory chronological game logs + per-metric Segment Trees for one player."""

    logs: list[dict[str, Any]]
    dates: list[date]
    trees: CustomHashMap[str, StatsSegmentTree]


class RollingStatsService:
    """Computes date-range and rolling-window basketball analytics in O(log N)."""

    def __init__(self, repository: BasketballRepository) -> None:
        self._repo = repository
        self._player_indices: CustomHashMap[int, _PlayerSeriesIndex] = CustomHashMap(
            initial_capacity=64
        )

    def invalidate_player(self, player_id: int) -> None:
        """Drop a player's in-memory trees so next read syncs cleanly with PostgreSQL."""
        self._player_indices.delete(player_id)

    def _get_or_build_index(self, player_id: int) -> _PlayerSeriesIndex:
        cached = self._player_indices.get(player_id)
        if cached is not None:
            return cached

        logs = self._repo.get_player_game_logs(player_id)
        dates = [row["game_date"] for row in logs]
        trees: CustomHashMap[str, StatsSegmentTree] = CustomHashMap(initial_capacity=16)

        for metric in SUPPORTED_METRICS:
            values = [float(row.get(metric, 0.0) or 0.0) for row in logs]
            trees.put(metric, StatsSegmentTree(values))

        index = _PlayerSeriesIndex(logs=logs, dates=dates, trees=trees)
        self._player_indices.put(player_id, index)
        return index

    def query_player_rolling_stats(
        self,
        player_id: int,
        metric: str = "points",
        from_date: date | None = None,
        to_date: date | None = None,
        last_n: int | None = None,
        milestone_target: float | None = None,
    ) -> dict[str, Any]:
        """Run Binary Search + Segment Tree query and compare latency with Linear Scan."""
        if metric not in SUPPORTED_METRICS:
            raise ValueError(
                f"Unsupported metric '{metric}'. Choose from: {sorted(SUPPORTED_METRICS)}"
            )

        player = self._repo.get_player_by_id(player_id)
        if player is None:
            raise KeyError(f"Player {player_id} not found")

        index = self._get_or_build_index(player_id)
        if not index.logs:
            return {
                "player": player,
                "metric": metric,
                "games_matched": 0,
                "aggregate": {"total": 0.0, "average": 0.0, "min": 0.0, "max": 0.0, "count": 0},
                "milestone_game": None,
                "series": [],
                "timing_us": {"binary_search_us": 0.0, "segment_tree_us": 0.0, "linear_scan_us": 0.0},
            }

        tree = index.trees.get(metric)
        assert tree is not None
        n = len(index.logs)

        t_bs_0 = time.perf_counter()
        if last_n is not None and last_n > 0:
            left = max(0, n - last_n)
            right = n - 1
            mode = f"last_{last_n}_games"
        elif from_date is not None or to_date is not None:
            start = from_date or index.dates[0]
            end = to_date or index.dates[-1]
            bounds = DateRangeBinarySearch.find_date_index_range(index.dates, start, end)
            if bounds is None:
                return {
                    "player": player,
                    "metric": metric,
                    "mode": "date_range",
                    "games_matched": 0,
                    "aggregate": {"total": 0.0, "average": 0.0, "min": 0.0, "max": 0.0, "count": 0},
                    "milestone_game": None,
                    "series": [],
                    "timing_us": {
                        "binary_search_us": round((time.perf_counter() - t_bs_0) * 1_000_000.0, 3),
                        "segment_tree_us": 0.0,
                        "linear_scan_us": 0.0,
                    },
                }
            left, right = bounds
            mode = "date_range"
        else:
            left, right = 0, n - 1
            mode = "full_season"
        bs_us = round((time.perf_counter() - t_bs_0) * 1_000_000.0, 3)

        # Segment Tree O(log N) query
        t_seg_0 = time.perf_counter()
        seg_agg = tree.query_range(left, right)
        seg_us = round((time.perf_counter() - t_seg_0) * 1_000_000.0, 3)

        # Naive Linear Scan O(N) baseline on the same slice for live comparison
        raw = tree.raw_values()
        t_lin_0 = time.perf_counter()
        _ = linear_range_query(raw, left, right)
        lin_us = round((time.perf_counter() - t_lin_0) * 1_000_000.0, 3)

        # Optional Binary Search milestone lookup on cumulative series
        milestone_game: dict[str, Any] | None = None
        if milestone_target is not None and milestone_target > 0:
            cumulative: list[float] = []
            running = 0.0
            for val in raw:
                running += val
                cumulative.append(running)
            m_idx = DateRangeBinarySearch.find_milestone_index(cumulative, milestone_target)
            if m_idx != -1:
                g = index.logs[m_idx]
                milestone_game = {
                    "game_number": m_idx + 1,
                    "game_date": str(g["game_date"]),
                    "cumulative_value": round(cumulative[m_idx], 2),
                    "matchup": f"{g['home_abbr']} vs {g['away_abbr']}",
                }

        # Build series for Plotly Line + Rolling Average chart
        series: list[dict[str, Any]] = []
        running_sum = 0.0
        for offset, idx in enumerate(range(left, right + 1), start=1):
            row = index.logs[idx]
            val = float(row.get(metric, 0.0) or 0.0)
            running_sum += val
            series.append(
                {
                    "game_index": idx + 1,
                    "game_id": int(row["game_id"]),
                    "game_date": str(row["game_date"]),
                    "matchup": f"{row['home_abbr']} vs {row['away_abbr']}",
                    "value": round(val, 2),
                    "running_avg": round(running_sum / offset, 2),
                    "points": int(row["points"]),
                    "rebounds": int(row["rebounds"]),
                    "assists": int(row["assists"]),
                    "efficiency": float(row["efficiency"]),
                }
            )

        return {
            "player": player,
            "metric": metric,
            "mode": mode,
            "index_bounds": {"left": left, "right": right},
            "games_matched": seg_agg.count,
            "aggregate": {
                "total": round(seg_agg.total, 2),
                "average": round(seg_agg.average, 2),
                "min": round(seg_agg.min_val, 2),
                "max": round(seg_agg.max_val, 2),
                "count": seg_agg.count,
            },
            "milestone_game": milestone_game,
            "series": series,
            "timing_us": {
                "binary_search_us": bs_us,
                "segment_tree_us": seg_us,
                "linear_scan_us": lin_us,
            },
        }
