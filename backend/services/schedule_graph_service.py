"""Schedule & Matchup Graph Module backed by BacktrackingScheduler and MatchupGraph."""

from __future__ import annotations

from datetime import date
from typing import Any

from backend.db.repositories import BasketballRepository
from backend.dsa.backtracking_scheduler import (
    BacktrackingScheduler,
    ScheduleConstraints,
    TeamSpec,
)
from backend.dsa.matchup_graph import MatchupGraph


class ScheduleGraphService:
    """Provides head-to-head graph analytics and constraint-based basketball scheduling."""

    def __init__(self, repository: BasketballRepository) -> None:
        self._repo = repository
        self._scheduler = BacktrackingScheduler()
        self._graph: MatchupGraph | None = None

    def invalidate_graph(self) -> None:
        """Force MatchupGraph rebuild after new games are recorded."""
        self._graph = None

    def _get_or_build_graph(self) -> MatchupGraph:
        if self._graph is not None:
            return self._graph
        graph = MatchupGraph()
        teams = self._repo.list_teams()
        for t in teams:
            graph.add_team(
                team_id=int(t["id"]),
                name=str(t["name"]),
                abbreviation=str(t["abbreviation"]),
                conference=str(t["conference"]),
            )
        games = self._repo.list_games(status="COMPLETED")
        for g in games:
            graph.record_game(
                home_team_id=int(g["home_team_id"]),
                away_team_id=int(g["away_team_id"]),
                home_score=int(g["home_score"]),
                away_score=int(g["away_score"]),
            )
        self._graph = graph
        return graph

    def get_head_to_head(self, team_a: int, team_b: int) -> dict[str, Any]:
        graph = self._get_or_build_graph()
        teams_map = {int(t["id"]): t for t in self._repo.list_teams()}
        if team_a not in teams_map or team_b not in teams_map:
            raise KeyError("One or both team IDs do not exist")

        edge = graph.get_head_to_head(team_a, team_b)
        win_path_ids = graph.find_transitive_win_path(team_a, team_b)
        win_path = [
            {
                "team_id": tid,
                "name": teams_map[tid]["name"],
                "abbreviation": teams_map[tid]["abbreviation"],
            }
            for tid in win_path_ids
            if tid in teams_map
        ]

        return {
            "team_a": teams_map[team_a],
            "team_b": teams_map[team_b],
            "direct_matchup": {
                "games_played": edge.games_played if edge else 0,
                "team_a_wins": edge.wins if edge else 0,
                "team_b_wins": edge.losses if edge else 0,
                "team_a_points_for": edge.points_for if edge else 0,
                "team_a_points_against": edge.points_against if edge else 0,
                "point_diff": edge.point_diff if edge else 0,
                "team_a_win_pct": edge.win_pct if edge else 0.0,
            },
            "transitive_win_path": win_path,
            "strength_of_schedule": graph.compute_strength_of_schedule(),
        }

    def get_matchup_network(self) -> dict[str, Any]:
        graph = self._get_or_build_graph()
        data = graph.export_network_data()
        data["strength_of_schedule"] = graph.compute_strength_of_schedule()
        return data

    def generate_schedule(
        self,
        team_count: int = 6,
        start_date: date | None = None,
        double_round_robin: bool = False,
        min_rest_days: int = 1,
        max_consecutive_home_away: int = 2,
        horizon_days: int | None = None,
        use_pruning: bool = True,
        compare_with_naive: bool = True,
        save_to_db: bool = False,
        tournament_name: str | None = None,
    ) -> dict[str, Any]:
        all_teams = self._repo.list_teams()
        if team_count < 2 or team_count > len(all_teams):
            raise ValueError(f"team_count must be between 2 and {len(all_teams)}")

        selected = all_teams[:team_count]
        team_specs = [
            TeamSpec(
                team_id=int(t["id"]),
                name=str(t["name"]),
                abbreviation=str(t["abbreviation"]),
                home_arena_id=int(t["home_arena_id"]),
            )
            for t in selected
        ]
        arena_lookup = {int(t["home_arena_id"]): str(t["arena_name"]) for t in selected}
        start = start_date or date(2026, 4, 1)

        constraints = ScheduleConstraints(
            teams=team_specs,
            start_date=start,
            double_round_robin=double_round_robin,
            min_rest_days=min_rest_days,
            max_consecutive_home_away=max_consecutive_home_away,
            horizon_days=horizon_days,
            use_pruning=use_pruning,
            max_nodes=30_000,
        )
        result = self._scheduler.generate(constraints)
        violations = (
            BacktrackingScheduler.validate_schedule(
                result.fixtures, min_rest_days, max_consecutive_home_away
            )
            if result.success
            else []
        )

        naive_comparison: dict[str, Any] | None = None
        if compare_with_naive and use_pruning:
            naive_constraints = ScheduleConstraints(
                teams=team_specs,
                start_date=start,
                double_round_robin=double_round_robin,
                min_rest_days=min_rest_days,
                max_consecutive_home_away=max_consecutive_home_away,
                horizon_days=result.horizon_days,
                use_pruning=False,
                max_nodes=25_000,
            )
            naive_res = self._scheduler.generate(naive_constraints)
            naive_comparison = {
                "success": naive_res.success,
                "nodes_explored": naive_res.nodes_explored,
                "elapsed_ms": naive_res.elapsed_ms,
                "message": naive_res.message,
            }

        fixtures_payload = [
            {
                "round_number": fx.round_number,
                "day_index": fx.day_index,
                "game_date": str(fx.game_date),
                "home_team_id": fx.home_team_id,
                "home_team_abbr": fx.home_team_abbr,
                "away_team_id": fx.away_team_id,
                "away_team_abbr": fx.away_team_abbr,
                "arena_id": fx.arena_id,
                "arena_name": arena_lookup.get(fx.arena_id, f"Arena {fx.arena_id}"),
            }
            for fx in result.fixtures
        ]

        saved_tournament: dict[str, Any] | None = None
        if save_to_db and result.success and result.fixtures:
            end_dt = max(fx.game_date for fx in result.fixtures)
            saved_tournament = self._repo.save_generated_tournament_schedule(
                name=tournament_name or f"CourtPulse Cup ({team_count} Teams)",
                season="2026-27",
                start_date=start,
                end_date=end_dt,
                fixtures=[
                    {
                        "home_team_id": fx.home_team_id,
                        "away_team_id": fx.away_team_id,
                        "arena_id": fx.arena_id,
                        "game_date": fx.game_date,
                        "round_number": fx.round_number,
                    }
                    for fx in result.fixtures
                ],
            )
            saved_tournament["start_date"] = str(saved_tournament["start_date"])
            saved_tournament["end_date"] = str(saved_tournament["end_date"])

        return {
            "success": result.success,
            "message": result.message,
            "horizon_days": result.horizon_days,
            "use_pruning": result.use_pruning,
            "nodes_explored": result.nodes_explored,
            "branches_pruned": result.branches_pruned,
            "elapsed_ms": result.elapsed_ms,
            "constraint_violations": violations,
            "naive_comparison": naive_comparison,
            "fixtures": fixtures_payload,
            "saved_tournament": saved_tournament,
        }
