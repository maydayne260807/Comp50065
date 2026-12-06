"""Backtracking Tournament Scheduler for Basketball Round-Robin Leagues.

Constraint:
- Every pair of teams plays once.
- No team plays more than one game in the same round.

Time Complexity:  O(R^M) worst-case (R = rounds, M = matchups), pruned early.
Space Complexity: O(M + R * T) for recursion stack and round assignments.
"""

from __future__ import annotations

from datetime import date, timedelta


def generate_round_robin_schedule(
    teams: list[str], start_date: date, rest_days: int = 2
) -> dict[str, object]:
    """Generate a conflict-free round-robin schedule using Backtracking."""
    n = len(teams)
    if n < 2 or n % 2 != 0:
        raise ValueError("Please provide an even number of teams (e.g., 4 or 6).")

    num_rounds = n - 1
    matchups: list[tuple[str, str]] = [
        (teams[i], teams[j]) for i in range(n) for j in range(i + 1, n)
    ]

    rounds: list[list[tuple[str, str]]] = [[] for _ in range(num_rounds)]
    busy_in_round: list[set[str]] = [set() for _ in range(num_rounds)]
    nodes_explored = 0

    def backtrack(idx: int) -> bool:
        nonlocal nodes_explored
        if idx == len(matchups):
            return True
        nodes_explored += 1
        home, away = matchups[idx]

        for r in range(num_rounds):
            if home not in busy_in_round[r] and away not in busy_in_round[r]:
                rounds[r].append((home, away))
                busy_in_round[r].add(home)
                busy_in_round[r].add(away)

                if backtrack(idx + 1):
                    return True

                # Undo choice (backtrack)
                rounds[r].pop()
                busy_in_round[r].remove(home)
                busy_in_round[r].remove(away)
        return False

    solved = backtrack(0)
    fixtures: list[dict[str, object]] = []
    if solved:
        for r_idx, games in enumerate(rounds):
            match_date = start_date + timedelta(days=r_idx * (rest_days + 1))
            for home, away in games:
                fixtures.append(
                    {
                        "Round": r_idx + 1,
                        "Date": str(match_date),
                        "Home Team": home,
                        "Away Team": away,
                    }
                )

    return {
        "success": solved,
        "nodes_explored": nodes_explored,
        "fixtures": fixtures,
    }


def validate_schedule(fixtures: list[dict[str, object]]) -> bool:
    """Return True if no team plays twice in the same round."""
    seen: dict[int, set[str]] = {}
    for fx in fixtures:
        rnd = int(fx["Round"])  # type: ignore[arg-type]
        home = str(fx["Home Team"])
        away = str(fx["Away Team"])
        busy = seen.setdefault(rnd, set())
        if home in busy or away in busy:
            return False
        busy.add(home)
        busy.add(away)
    return True
