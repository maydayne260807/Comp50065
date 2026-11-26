"""Weighted Matchup Graph implemented from scratch using CustomHashMap adjacency lists.

Algorithm Integration Point:
- Schedule & Matchup Graph Module:
  - Head-to-Head record lookup in O(1) average time
  - Shortest transitive win path between two teams using BFS in O(V + E)
  - Strength of Schedule (SOS) computation across opponent win percentages in O(V + E)

Space Complexity:
- O(V + E) where V is teams and E is unique played matchup pairs
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.dsa.hash_map import CustomHashMap


@dataclass
class MatchupEdge:
    """Directed matchup aggregate from team_id -> opponent_id."""

    team_id: int
    opponent_id: int
    games_played: int = 0
    wins: int = 0
    losses: int = 0
    points_for: int = 0
    points_against: int = 0

    @property
    def point_diff(self) -> int:
        return self.points_for - self.points_against

    @property
    def win_pct(self) -> float:
        return round((self.wins / self.games_played) * 100.0, 2) if self.games_played else 0.0


class MatchupGraph:
    """Adjacency-list basketball matchup graph backed by CustomHashMap."""

    def __init__(self) -> None:
        self._teams: CustomHashMap[int, dict[str, object]] = CustomHashMap(initial_capacity=32)
        self._adj: CustomHashMap[int, CustomHashMap[int, MatchupEdge]] = CustomHashMap(
            initial_capacity=32
        )

    def add_team(self, team_id: int, name: str, abbreviation: str, conference: str = "") -> None:
        """Register a team vertex in the graph."""
        self._teams.put(
            team_id,
            {
                "id": team_id,
                "name": name,
                "abbreviation": abbreviation,
                "conference": conference,
            },
        )
        if not self._adj.contains(team_id):
            self._adj.put(team_id, CustomHashMap(initial_capacity=16))

    def record_game(
        self, home_team_id: int, away_team_id: int, home_score: int, away_score: int
    ) -> None:
        """Record a completed basketball game on both directed edges in O(1) average."""
        if not self._adj.contains(home_team_id):
            self._adj.put(home_team_id, CustomHashMap(initial_capacity=16))
        if not self._adj.contains(away_team_id):
            self._adj.put(away_team_id, CustomHashMap(initial_capacity=16))

        home_adj = self._adj.get(home_team_id)
        away_adj = self._adj.get(away_team_id)
        assert home_adj is not None and away_adj is not None

        h_edge = home_adj.get(away_team_id)
        if h_edge is None:
            h_edge = MatchupEdge(team_id=home_team_id, opponent_id=away_team_id)
            home_adj.put(away_team_id, h_edge)

        a_edge = away_adj.get(home_team_id)
        if a_edge is None:
            a_edge = MatchupEdge(team_id=away_team_id, opponent_id=home_team_id)
            away_adj.put(home_team_id, a_edge)

        h_edge.games_played += 1
        a_edge.games_played += 1
        h_edge.points_for += home_score
        h_edge.points_against += away_score
        a_edge.points_for += away_score
        a_edge.points_against += home_score

        if home_score > away_score:
            h_edge.wins += 1
            a_edge.losses += 1
        elif away_score > home_score:
            a_edge.wins += 1
            h_edge.losses += 1

    def get_head_to_head(self, team_a: int, team_b: int) -> MatchupEdge | None:
        """Look up directed head-to-head stats from team_a's perspective in O(1)."""
        adj_a = self._adj.get(team_a)
        if adj_a is None:
            return None
        return adj_a.get(team_b)

    def get_team_record(self, team_id: int) -> dict[str, int | float]:
        """Aggregate total wins, losses, and win percentage for a single team."""
        adj = self._adj.get(team_id)
        if adj is None:
            return {"games_played": 0, "wins": 0, "losses": 0, "win_pct": 0.0, "point_diff": 0}
        games = wins = losses = pt_diff = 0
        for edge in adj.values():
            games += edge.games_played
            wins += edge.wins
            losses += edge.losses
            pt_diff += edge.point_diff
        win_pct = round((wins / games) * 100.0, 2) if games > 0 else 0.0
        return {
            "games_played": games,
            "wins": wins,
            "losses": losses,
            "win_pct": win_pct,
            "point_diff": pt_diff,
        }

    def find_transitive_win_path(self, source_team: int, target_team: int) -> list[int]:
        """Find the shortest chain of teams A -> X -> ... -> B where each team
        has beaten the next at least once, using Breadth-First Search in O(V + E).
        """
        if source_team == target_team:
            return [source_team]
        if not self._adj.contains(source_team) or not self._adj.contains(target_team):
            return []

        visited: CustomHashMap[int, bool] = CustomHashMap(initial_capacity=32)
        parent: CustomHashMap[int, int] = CustomHashMap(initial_capacity=32)
        queue: list[int] = [source_team]
        q_head = 0
        visited.put(source_team, True)

        while q_head < len(queue):
            curr = queue[q_head]
            q_head += 1
            neighbors = self._adj.get(curr)
            if neighbors is None:
                continue
            for opp_id, edge in neighbors.items():
                if edge.wins <= 0 or visited.contains(opp_id):
                    continue
                visited.put(opp_id, True)
                parent.put(opp_id, curr)
                if opp_id == target_team:
                    # Reconstruct shortest path
                    path: list[int] = [target_team]
                    node = target_team
                    while node != source_team:
                        prev = parent.get(node)
                        assert prev is not None
                        path.append(prev)
                        node = prev
                    path.reverse()
                    return path
                queue.append(opp_id)
        return []

    def compute_strength_of_schedule(self) -> list[dict[str, object]]:
        """Compute Strength of Schedule (weighted average opponent win %) for all teams."""
        win_pct_map: CustomHashMap[int, float] = CustomHashMap(initial_capacity=32)
        team_ids = self._teams.keys()
        for tid in team_ids:
            rec = self.get_team_record(tid)
            win_pct_map.put(tid, float(rec["win_pct"]))

        results: list[dict[str, object]] = []
        for tid in team_ids:
            info = self._teams.get(tid) or {"id": tid, "name": f"Team {tid}", "abbreviation": f"T{tid}"}
            rec = self.get_team_record(tid)
            adj = self._adj.get(tid)
            weighted_sum = 0.0
            total_games = 0
            if adj is not None:
                for opp_id, edge in adj.items():
                    opp_wp = win_pct_map.get(opp_id, 50.0) or 0.0
                    weighted_sum += opp_wp * edge.games_played
                    total_games += edge.games_played
            sos = round(weighted_sum / total_games, 2) if total_games > 0 else 0.0
            results.append(
                {
                    "team_id": tid,
                    "name": info["name"],
                    "abbreviation": info["abbreviation"],
                    "wins": rec["wins"],
                    "losses": rec["losses"],
                    "win_pct": rec["win_pct"],
                    "point_diff": rec["point_diff"],
                    "strength_of_schedule": sos,
                }
            )

        results.sort(key=lambda r: float(r["strength_of_schedule"]), reverse=True)
        return results

    def export_network_data(self) -> dict[str, list[dict[str, object]]]:
        """Export vertices and undirected matchup summaries for Plotly network graphs."""
        nodes: list[dict[str, object]] = []
        for tid in self._teams.keys():
            info = self._teams.get(tid)
            if info is None:
                continue
            rec = self.get_team_record(tid)
            nodes.append(
                {
                    "id": tid,
                    "name": info["name"],
                    "abbreviation": info["abbreviation"],
                    "conference": info.get("conference", ""),
                    "wins": rec["wins"],
                    "losses": rec["losses"],
                    "win_pct": rec["win_pct"],
                }
            )

        edges: list[dict[str, object]] = []
        seen_pairs: CustomHashMap[str, bool] = CustomHashMap(initial_capacity=128)
        for tid in self._adj.keys():
            adj = self._adj.get(tid)
            if adj is None:
                continue
            for opp_id, edge in adj.items():
                pair_key = f"{min(tid, opp_id)}-{max(tid, opp_id)}"
                if seen_pairs.contains(pair_key):
                    continue
                seen_pairs.put(pair_key, True)
                edges.append(
                    {
                        "source": tid,
                        "target": opp_id,
                        "games_played": edge.games_played,
                        "source_wins": edge.wins,
                        "target_wins": edge.losses,
                        "point_diff": edge.point_diff,
                    }
                )
        return {"nodes": nodes, "edges": edges}
