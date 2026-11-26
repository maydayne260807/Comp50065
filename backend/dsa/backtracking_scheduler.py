"""Constraint-Satisfaction Backtracking Scheduler for Basketball Tournaments.

Algorithm Integration Point:
- Schedule & Matchup Graph Module -> generates conflict-free basketball schedules
  respecting realistic NBA/pro constraints:
  1. Single or Double Round-Robin pairings
  2. No team plays two games on the same day
  3. No arena double-booking on the same day
  4. Minimum rest days between games (min_rest_days >= 1 eliminates Back-to-Back games)
  5. Maximum consecutive home or away games (max_consecutive_home_away)

Optimization Strategies (toggleable via use_pruning for empirical benchmarking):
- Forward Checking: immediately prune branch if any remaining fixture has 0 valid days
- MRV (Minimum Remaining Values): always schedule the most constrained fixture next

Time Complexity:
- Worst-case O(H^M) where H is horizon days and M is total fixtures (NP-hard CSP)
- In practice, MRV + Forward Checking reduces explored states by orders of magnitude

Space Complexity:
- O(M + T * H) for recursion stack and team/arena availability tables
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class TeamSpec:
    """Minimal team metadata needed for tournament scheduling."""

    team_id: int
    name: str
    abbreviation: str
    home_arena_id: int


@dataclass(frozen=True)
class ScheduleConstraints:
    """Scheduling constraints for a basketball tournament."""

    teams: list[TeamSpec]
    start_date: date
    double_round_robin: bool = False
    min_rest_days: int = 1
    max_consecutive_home_away: int = 2
    horizon_days: int | None = None
    use_pruning: bool = True
    max_nodes: int = 40_000


@dataclass(frozen=True)
class ScheduledFixture:
    """A single scheduled basketball game."""

    round_number: int
    day_index: int
    game_date: date
    home_team_id: int
    home_team_abbr: str
    away_team_id: int
    away_team_abbr: str
    arena_id: int


@dataclass(frozen=True)
class ScheduleResult:
    """Outcome and algorithmic search metrics of the backtracking scheduler."""

    success: bool
    fixtures: list[ScheduledFixture]
    nodes_explored: int
    branches_pruned: int
    elapsed_ms: float
    horizon_days: int
    use_pruning: bool
    message: str


class BacktrackingScheduler:
    """Backtracking CSP solver for basketball tournament scheduling."""

    def generate(self, constraints: ScheduleConstraints) -> ScheduleResult:
        t0 = time.perf_counter()
        teams = constraints.teams
        num_teams = len(teams)
        if num_teams < 2:
            return ScheduleResult(
                success=False,
                fixtures=[],
                nodes_explored=0,
                branches_pruned=0,
                elapsed_ms=0.0,
                horizon_days=0,
                use_pruning=constraints.use_pruning,
                message="At least 2 teams are required to generate a schedule.",
            )

        team_by_id = {t.team_id: t for t in teams}
        # Build all required directed (home_id, away_id, arena_id) games
        games: list[tuple[int, int, int]] = []
        for i in range(num_teams):
            for j in range(i + 1, num_teams):
                t_i = teams[i]
                t_j = teams[j]
                if (i + j) % 2 == 0:
                    games.append((t_i.team_id, t_j.team_id, t_i.home_arena_id))
                else:
                    games.append((t_j.team_id, t_i.team_id, t_j.home_arena_id))
                if constraints.double_round_robin:
                    # Reverse home/away leg
                    if (i + j) % 2 == 0:
                        games.append((t_j.team_id, t_i.team_id, t_j.home_arena_id))
                    else:
                        games.append((t_i.team_id, t_j.team_id, t_i.home_arena_id))

        num_games = len(games)
        min_rounds = (num_teams - 1) if (num_teams % 2 == 0) else num_teams
        if constraints.double_round_robin:
            min_rounds *= 2
        step = constraints.min_rest_days + 1
        default_horizon = (min_rounds - 1) * step + 1 + max(2, step)
        horizon = constraints.horizon_days if constraints.horizon_days is not None else default_horizon

        # Mutable search state
        # team_schedule[team_id] = list of (day_index, is_home)
        team_schedule: dict[int, list[tuple[int, bool]]] = {t.team_id: [] for t in teams}
        arena_booked: dict[int, set[int]] = {}
        day_load: list[int] = [0] * horizon
        assigned_day: list[int] = [-1] * num_games
        unassigned: list[int] = list(range(num_games))

        nodes_explored = 0
        branches_pruned = 0
        node_limit_hit = False

        min_gap = constraints.min_rest_days + 1
        max_streak = constraints.max_consecutive_home_away

        def violates_streak(entries: list[tuple[int, bool]], new_day: int, is_home: bool) -> bool:
            if max_streak <= 0:
                return False
            combined = entries + [(new_day, is_home)]
            combined.sort(key=lambda x: x[0])
            streak = 1
            for idx in range(1, len(combined)):
                if combined[idx][1] == combined[idx - 1][1]:
                    streak += 1
                    if streak > max_streak:
                        return True
                else:
                    streak = 1
            return False

        def is_day_valid(game_idx: int, day: int) -> bool:
            home_id, away_id, arena_id = games[game_idx]
            booked_days = arena_booked.get(arena_id)
            if booked_days is not None and day in booked_days:
                return False

            # Check rest-day constraint (automatically prevents same-day double booking)
            for d, _ in team_schedule[home_id]:
                if abs(d - day) < min_gap:
                    return False
            for d, _ in team_schedule[away_id]:
                if abs(d - day) < min_gap:
                    return False

            if violates_streak(team_schedule[home_id], day, True):
                return False
            if violates_streak(team_schedule[away_id], day, False):
                return False
            return True

        def get_valid_days(game_idx: int) -> list[int]:
            return [d for d in range(horizon) if is_day_valid(game_idx, d)]

        def backtrack(remaining: list[int]) -> bool:
            nonlocal nodes_explored, branches_pruned, node_limit_hit
            if not remaining:
                return True
            if nodes_explored >= constraints.max_nodes:
                node_limit_hit = True
                return False

            nodes_explored += 1

            if constraints.use_pruning:
                # Forward Checking + MRV (Minimum Remaining Values)
                best_pos = -1
                best_days: list[int] | None = None
                for pos, g_idx in enumerate(remaining):
                    valid_days = get_valid_days(g_idx)
                    if not valid_days:
                        branches_pruned += 1
                        return False
                    if best_days is None or len(valid_days) < len(best_days):
                        best_days = valid_days
                        best_pos = pos
                        if len(best_days) == 1:
                            break
                assert best_days is not None
                chosen_game = remaining[best_pos]
                next_remaining = remaining[:best_pos] + remaining[best_pos + 1 :]
                # LCV heuristic: prefer less-loaded matchdays first to keep options open
                candidate_days = sorted(best_days, key=lambda d: (day_load[d], d))
            else:
                # Naive Backtracking: fixed sequential game order, full day sweep
                chosen_game = remaining[0]
                next_remaining = remaining[1:]
                candidate_days = list(range(horizon))

            home_id, away_id, arena_id = games[chosen_game]
            if arena_id not in arena_booked:
                arena_booked[arena_id] = set()

            for day in candidate_days:
                if not constraints.use_pruning and not is_day_valid(chosen_game, day):
                    continue

                # Apply assignment
                assigned_day[chosen_game] = day
                team_schedule[home_id].append((day, True))
                team_schedule[away_id].append((day, False))
                arena_booked[arena_id].add(day)
                day_load[day] += 1

                if backtrack(next_remaining):
                    return True

                # Undo assignment (Backtrack)
                assigned_day[chosen_game] = -1
                team_schedule[home_id].pop()
                team_schedule[away_id].pop()
                arena_booked[arena_id].remove(day)
                day_load[day] -= 1

                if node_limit_hit:
                    return False

            return False

        solved = backtrack(unassigned)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        if not solved:
            reason = (
                f"Search limit ({constraints.max_nodes} nodes) reached without solution."
                if node_limit_hit
                else "No feasible schedule satisfies all constraints within the given horizon."
            )
            return ScheduleResult(
                success=False,
                fixtures=[],
                nodes_explored=nodes_explored,
                branches_pruned=branches_pruned,
                elapsed_ms=elapsed_ms,
                horizon_days=horizon,
                use_pruning=constraints.use_pruning,
                message=reason,
            )

        # Build sorted fixtures and assign sequential round numbers by unique matchdays
        unique_days = sorted(set(assigned_day))
        day_to_round = {d: idx + 1 for idx, d in enumerate(unique_days)}
        fixtures: list[ScheduledFixture] = []
        for g_idx, day in enumerate(assigned_day):
            home_id, away_id, arena_id = games[g_idx]
            fixtures.append(
                ScheduledFixture(
                    round_number=day_to_round[day],
                    day_index=day,
                    game_date=constraints.start_date + timedelta(days=day),
                    home_team_id=home_id,
                    home_team_abbr=team_by_id[home_id].abbreviation,
                    away_team_id=away_id,
                    away_team_abbr=team_by_id[away_id].abbreviation,
                    arena_id=arena_id,
                )
            )
        fixtures.sort(key=lambda f: (f.day_index, f.home_team_id))

        return ScheduleResult(
            success=True,
            fixtures=fixtures,
            nodes_explored=nodes_explored,
            branches_pruned=branches_pruned,
            elapsed_ms=elapsed_ms,
            horizon_days=horizon,
            use_pruning=constraints.use_pruning,
            message=(
                f"Generated {len(fixtures)} conflict-free fixtures across "
                f"{len(unique_days)} matchdays."
            ),
        )

    @staticmethod
    def validate_schedule(
        fixtures: list[ScheduledFixture],
        min_rest_days: int,
        max_consecutive_home_away: int,
    ) -> list[str]:
        """Independently verify that a generated schedule satisfies every constraint."""
        violations: list[str] = []
        arena_days: set[tuple[int, int]] = set()
        team_entries: dict[int, list[tuple[int, bool]]] = {}

        for fx in fixtures:
            key = (fx.arena_id, fx.day_index)
            if key in arena_days:
                violations.append(
                    f"Arena {fx.arena_id} double-booked on day {fx.day_index}"
                )
            arena_days.add(key)

            team_entries.setdefault(fx.home_team_id, []).append((fx.day_index, True))
            team_entries.setdefault(fx.away_team_id, []).append((fx.day_index, False))

        min_gap = min_rest_days + 1
        for tid, entries in team_entries.items():
            entries.sort(key=lambda e: e[0])
            streak = 1
            for i in range(1, len(entries)):
                gap = entries[i][0] - entries[i - 1][0]
                if gap < min_gap:
                    violations.append(
                        f"Team {tid} violates min_rest_days={min_rest_days} "
                        f"(played days {entries[i - 1][0]} and {entries[i][0]})"
                    )
                if max_consecutive_home_away > 0:
                    if entries[i][1] == entries[i - 1][1]:
                        streak += 1
                        if streak > max_consecutive_home_away:
                            violations.append(
                                f"Team {tid} exceeds max_consecutive_home_away={max_consecutive_home_away}"
                            )
                    else:
                        streak = 1
        return violations
