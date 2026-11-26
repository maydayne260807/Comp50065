"""Core Analytics Engine orchestrating LRU Cache, PostgreSQL, and 3 DSA modules."""

from __future__ import annotations

import copy
import time
from datetime import date
from typing import Any

from backend.config import settings
from backend.db.repositories import BasketballRepository
from backend.dsa.lru_cache import LRUCache
from backend.services.benchmark_service import BenchmarkService
from backend.services.leaderboard_service import LeaderboardService
from backend.services.rolling_stats_service import RollingStatsService
from backend.services.schedule_graph_service import ScheduleGraphService


class CoreAnalyticsEngine:
    """Central orchestrator sitting between API Gateway, DSA Modules, Cache, and PostgreSQL."""

    def __init__(
        self,
        repository: BasketballRepository,
        cache_capacity: int | None = None,
    ) -> None:
        self.repo = repository
        self.cache: LRUCache[str, dict[str, Any]] = LRUCache(
            capacity=cache_capacity or settings.lru_cache_capacity
        )
        self.rolling_stats = RollingStatsService(repository)
        self.leaderboard = LeaderboardService(repository)
        self.schedule_graph = ScheduleGraphService(repository)
        self.benchmark = BenchmarkService()

    def _cached_execute(self, cache_key: str, compute_fn) -> dict[str, Any]:
        """Cache-Aside lookup via O(1) LRU Cache with live latency telemetry."""
        t0 = time.perf_counter()
        cached_val = self.cache.get(cache_key)
        if cached_val is not None:
            payload = copy.deepcopy(cached_val)
            payload["cache_status"] = "HIT"
            payload["cache_key"] = cache_key
            payload["engine_latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
            return payload

        result = compute_fn()
        self.cache.put(cache_key, copy.deepcopy(result))
        result["cache_status"] = "MISS"
        result["cache_key"] = cache_key
        result["engine_latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
        return result

    def get_rolling_stats(
        self,
        player_id: int,
        metric: str = "points",
        from_date: date | None = None,
        to_date: date | None = None,
        last_n: int | None = None,
        milestone_target: float | None = None,
    ) -> dict[str, Any]:
        cache_key = (
            f"rolling:player:{player_id}:{metric}:"
            f"{from_date}:{to_date}:{last_n}:{milestone_target}"
        )
        return self._cached_execute(
            cache_key,
            lambda: self.rolling_stats.query_player_rolling_stats(
                player_id=player_id,
                metric=metric,
                from_date=from_date,
                to_date=to_date,
                last_n=last_n,
                milestone_target=milestone_target,
            ),
        )

    def get_leaderboard(
        self, metric: str = "efficiency", k: int = 10, position: str = "ALL"
    ) -> dict[str, Any]:
        cache_key = f"leaderboard:{metric}:{k}:{position.upper()}"
        return self._cached_execute(
            cache_key,
            lambda: self.leaderboard.get_leaderboard(metric=metric, k=k, position=position),
        )

    def get_head_to_head(self, team_a: int, team_b: int) -> dict[str, Any]:
        cache_key = f"matchup:h2h:{team_a}:{team_b}"
        return self._cached_execute(
            cache_key,
            lambda: self.schedule_graph.get_head_to_head(team_a=team_a, team_b=team_b),
        )

    def get_matchup_network(self) -> dict[str, Any]:
        cache_key = "matchup:network:all"
        return self._cached_execute(cache_key, self.schedule_graph.get_matchup_network)

    def record_new_game_stat(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Write a new box-score to PostgreSQL and invalidate affected DSA caches."""
        created = self.repo.create_game_with_stat(**payload)
        player_id = int(payload["player_id"])

        # Synchronize in-memory DSA state & invalidate stale LRU cache entries
        self.rolling_stats.invalidate_player(player_id)
        self.schedule_graph.invalidate_graph()
        inv_rolling = self.cache.invalidate_prefix(f"rolling:player:{player_id}:")
        inv_lb = self.cache.invalidate_prefix("leaderboard:")
        inv_graph = self.cache.invalidate_prefix("matchup:")

        return {
            "created_stat": {
                **created,
                "game_date": str(created["game_date"]),
            },
            "cache_invalidated": {
                "rolling_keys_removed": inv_rolling,
                "leaderboard_keys_removed": inv_lb,
                "matchup_keys_removed": inv_graph,
            },
        }

    def generate_schedule(self, **kwargs: Any) -> dict[str, Any]:
        result = self.schedule_graph.generate_schedule(**kwargs)
        if kwargs.get("save_to_db") and result.get("success"):
            self.cache.invalidate_prefix("matchup:")
        return result

    def clear_cache(self) -> dict[str, Any]:
        self.cache.clear()
        return self.cache.get_metrics()
