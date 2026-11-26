"""Unit tests for MatchupGraph and BacktrackingScheduler."""

from __future__ import annotations

from datetime import date

from backend.dsa.backtracking_scheduler import (
    BacktrackingScheduler,
    ScheduleConstraints,
    TeamSpec,
)
from backend.dsa.matchup_graph import MatchupGraph


def test_matchup_graph_head_to_head_bfs_and_sos() -> None:
    graph = MatchupGraph()
    graph.add_team(1, "Metro Skyline", "SKY", "EAST")
    graph.add_team(2, "Boston Harbor Hawks", "BHH", "EAST")
    graph.add_team(3, "Denver Summit", "DEN", "WEST")
    graph.add_team(4, "Pacific Wave", "PAC", "WEST")

    graph.record_game(1, 2, 112, 104)  # 1 beat 2
    graph.record_game(2, 3, 109, 101)  # 2 beat 3
    graph.record_game(3, 4, 118, 110)  # 3 beat 4

    h2h = graph.get_head_to_head(1, 2)
    assert h2h is not None
    assert h2h.wins == 1
    assert h2h.losses == 0
    assert h2h.point_diff == 8

    # Shortest transitive win path: 1 -> 2 -> 3 -> 4
    assert graph.find_transitive_win_path(1, 4) == [1, 2, 3, 4]
    # No path backwards from 4 to 1
    assert graph.find_transitive_win_path(4, 1) == []

    sos = graph.compute_strength_of_schedule()
    assert len(sos) == 4
    network = graph.export_network_data()
    assert len(network["nodes"]) == 4
    assert len(network["edges"]) == 3


def test_backtracking_scheduler_satisfies_basketball_constraints() -> None:
    teams = [
        TeamSpec(team_id=i, name=f"Team {i}", abbreviation=f"T{i}", home_arena_id=100 + i)
        for i in range(1, 7)
    ]
    scheduler = BacktrackingScheduler()
    constraints = ScheduleConstraints(
        teams=teams,
        start_date=date(2026, 1, 10),
        double_round_robin=False,
        min_rest_days=1,  # No Back-to-Back games allowed
        max_consecutive_home_away=2,
        use_pruning=True,
    )
    result = scheduler.generate(constraints)
    assert result.success is True
    assert len(result.fixtures) == 15  # C(6, 2) = 15 games

    violations = BacktrackingScheduler.validate_schedule(
        result.fixtures,
        min_rest_days=constraints.min_rest_days,
        max_consecutive_home_away=constraints.max_consecutive_home_away,
    )
    assert violations == []


def test_backtracking_infeasible_horizon() -> None:
    teams = [
        TeamSpec(team_id=i, name=f"Team {i}", abbreviation=f"T{i}", home_arena_id=100 + i)
        for i in range(1, 5)
    ]
    scheduler = BacktrackingScheduler()
    # 4 teams single round-robin needs at least 3 distinct matchdays; horizon=2 is impossible
    result = scheduler.generate(
        ScheduleConstraints(
            teams=teams,
            start_date=date(2026, 2, 1),
            min_rest_days=1,
            horizon_days=2,
            use_pruning=True,
        )
    )
    assert result.success is False
    assert result.fixtures == []
