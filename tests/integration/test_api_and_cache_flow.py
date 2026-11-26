"""End-to-end integration tests for FastAPI API Gateway, Auth, LRU Cache, and DSA Engine.

Uses an in-memory repository implementing the same contract as BasketballRepository
so the full HTTP/REST JSON stack can be verified deterministically without needing
an active PostgreSQL service.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from backend.db.repositories import compute_basketball_efficiency, hash_password
from backend.main import create_app


class _InMemoryBasketballRepo:
    """Lightweight in-memory test double matching BasketballRepository's interface."""

    def __init__(self) -> None:
        self.users = [
            {
                "id": 1,
                "username": "coach",
                "email": "coach@courtpulse.local",
                "password_hash": hash_password("coach123"),
                "role": "COACH",
                "created_at": "2026-01-01T00:00:00",
            }
        ]
        self.teams = [
            {"id": i, "name": f"Team {i}", "abbreviation": f"T{i}", "conference": "EAST" if i <= 3 else "WEST",
             "home_arena_id": 100 + i, "arena_name": f"Arena {i}", "city": f"City {i}", "founded_year": 1980}
            for i in range(1, 7)
        ]
        self.players = [
            {"id": 1, "team_id": 1, "team_name": "Team 1", "team_abbr": "T1", "full_name": "Marcus Vance", "position": "PG", "jersey_number": 3, "height_cm": 191, "age": 25},
            {"id": 2, "team_id": 2, "team_name": "Team 2", "team_abbr": "T2", "full_name": "Luka Kovacs", "position": "SF", "jersey_number": 7, "height_cm": 203, "age": 27},
            {"id": 3, "team_id": 3, "team_name": "Team 3", "team_abbr": "T3", "full_name": "Victor Okafor", "position": "C", "jersey_number": 21, "height_cm": 216, "age": 24},
            {"id": 4, "team_id": 4, "team_name": "Team 4", "team_abbr": "T4", "full_name": "Jalen Brooks", "position": "SG", "jersey_number": 11, "height_cm": 196, "age": 23},
        ]
        self.tournaments = [
            {"id": 1, "name": "Test League", "season": "2025-26", "start_date": date(2025, 10, 22), "end_date": date(2026, 3, 1), "status": "ACTIVE"}
        ]
        self.games = [
            {"id": 1, "tournament_id": 1, "home_team_id": 1, "home_team_name": "Team 1", "home_team_abbr": "T1",
             "away_team_id": 2, "away_team_name": "Team 2", "away_team_abbr": "T2",
             "arena_id": 101, "arena_name": "Arena 1", "game_date": date(2025, 11, 1),
             "round_number": 1, "home_score": 112, "away_score": 105, "status": "COMPLETED"},
            {"id": 2, "tournament_id": 1, "home_team_id": 2, "home_team_name": "Team 2", "home_team_abbr": "T2",
             "away_team_id": 3, "away_team_name": "Team 3", "away_team_abbr": "T3",
             "arena_id": 102, "arena_name": "Arena 2", "game_date": date(2025, 11, 5),
             "round_number": 2, "home_score": 108, "away_score": 101, "status": "COMPLETED"},
            {"id": 3, "tournament_id": 1, "home_team_id": 1, "home_team_name": "Team 1", "home_team_abbr": "T1",
             "away_team_id": 3, "away_team_name": "Team 3", "away_team_abbr": "T3",
             "arena_id": 101, "arena_name": "Arena 1", "game_date": date(2025, 11, 10),
             "round_number": 3, "home_score": 115, "away_score": 109, "status": "COMPLETED"},
        ]
        self.stats = [
            {"id": 1, "game_id": 1, "player_id": 1, "game_date": date(2025, 11, 1), "round_number": 1,
             "home_team_id": 1, "home_abbr": "T1", "away_team_id": 2, "away_abbr": "T2",
             "home_score": 112, "away_score": 105, "minutes_played": 34, "points": 28, "rebounds": 6,
             "assists": 9, "steals": 2, "blocks": 0, "turnovers": 2, "fg_made": 10, "fg_attempted": 18,
             "three_pm": 4, "three_pa": 8, "ft_made": 4, "ft_attempted": 5, "efficiency": 34.0,
             "fg_pct": 55.56, "three_pt_pct": 50.0},
            {"id": 2, "game_id": 3, "player_id": 1, "game_date": date(2025, 11, 10), "round_number": 3,
             "home_team_id": 1, "home_abbr": "T1", "away_team_id": 3, "away_abbr": "T3",
             "home_score": 115, "away_score": 109, "minutes_played": 36, "points": 32, "rebounds": 5,
             "assists": 11, "steals": 3, "blocks": 1, "turnovers": 3, "fg_made": 12, "fg_attempted": 20,
             "three_pm": 3, "three_pa": 7, "ft_made": 5, "ft_attempted": 6, "efficiency": 40.0,
             "fg_pct": 60.0, "three_pt_pct": 42.86},
            {"id": 3, "game_id": 1, "player_id": 2, "game_date": date(2025, 11, 1), "round_number": 1,
             "home_team_id": 1, "home_abbr": "T1", "away_team_id": 2, "away_abbr": "T2",
             "home_score": 112, "away_score": 105, "minutes_played": 35, "points": 22, "rebounds": 8,
             "assists": 5, "steals": 1, "blocks": 1, "turnovers": 3, "fg_made": 8, "fg_attempted": 17,
             "three_pm": 2, "three_pa": 6, "ft_made": 4, "ft_attempted": 5, "efficiency": 24.0,
             "fg_pct": 47.06, "three_pt_pct": 33.33},
            {"id": 4, "game_id": 2, "player_id": 3, "game_date": date(2025, 11, 5), "round_number": 2,
             "home_team_id": 2, "home_abbr": "T2", "away_team_id": 3, "away_abbr": "T3",
             "home_score": 108, "away_score": 101, "minutes_played": 30, "points": 12, "rebounds": 11,
             "assists": 2, "steals": 0, "blocks": 3, "turnovers": 2, "fg_made": 5, "fg_attempted": 11,
             "three_pm": 0, "three_pa": 1, "ft_made": 2, "ft_attempted": 4, "efficiency": 18.0,
             "fg_pct": 45.45, "three_pt_pct": 0.0},
            {"id": 5, "game_id": 2, "player_id": 4, "game_date": date(2025, 11, 5), "round_number": 2,
             "home_team_id": 2, "home_abbr": "T2", "away_team_id": 3, "away_abbr": "T3",
             "home_score": 108, "away_score": 101, "minutes_played": 20, "points": 6, "rebounds": 2,
             "assists": 1, "steals": 0, "blocks": 0, "turnovers": 4, "fg_made": 2, "fg_attempted": 9,
             "three_pm": 1, "three_pa": 5, "ft_made": 1, "ft_attempted": 2, "efficiency": -3.0,
             "fg_pct": 22.22, "three_pt_pct": 20.0},
        ]

    def get_user_by_username(self, username: str):
        return next((u for u in self.users if u["username"] == username), None)

    def create_user(self, username: str, email: str, password: str, role: str = "ANALYST"):
        user = {
            "id": len(self.users) + 1,
            "username": username,
            "email": email,
            "password_hash": hash_password(password),
            "role": role,
            "created_at": "2026-01-01T00:00:00",
        }
        self.users.append(user)
        return user

    def get_overview_counts(self):
        return {
            "arenas": 6,
            "teams": len(self.teams),
            "players": len(self.players),
            "tournaments": len(self.tournaments),
            "games": len(self.games),
            "player_game_stats": len(self.stats),
        }

    def list_teams(self):
        return list(self.teams)

    def list_players(self, team_id=None, position=None):
        res = self.players
        if team_id is not None:
            res = [p for p in res if p["team_id"] == team_id]
        if position and position.upper() != "ALL":
            res = [p for p in res if p["position"] == position.upper()]
        return list(res)

    def get_player_by_id(self, player_id: int):
        return next((p for p in self.players if p["id"] == player_id), None)

    def list_tournaments(self):
        return list(self.tournaments)

    def list_games(self, tournament_id=None, status=None):
        res = self.games
        if status:
            res = [g for g in res if g["status"] == status.upper()]
        return list(res)

    def get_player_game_logs(self, player_id: int):
        logs = [s for s in self.stats if s["player_id"] == player_id]
        logs.sort(key=lambda s: (s["game_date"], s["game_id"]))
        return logs

    def get_player_aggregated_metrics(self, position=None):
        rows = []
        for p in self.list_players(position=position):
            logs = self.get_player_game_logs(p["id"])
            if not logs:
                continue
            n = len(logs)
            rows.append(
                {
                    "player_id": p["id"],
                    "full_name": p["full_name"],
                    "position": p["position"],
                    "jersey_number": p["jersey_number"],
                    "team_id": p["team_id"],
                    "team_name": p["team_name"],
                    "team_abbr": p["team_abbr"],
                    "games_played": n,
                    "points": round(sum(x["points"] for x in logs) / n, 2),
                    "rebounds": round(sum(x["rebounds"] for x in logs) / n, 2),
                    "assists": round(sum(x["assists"] for x in logs) / n, 2),
                    "steals": round(sum(x["steals"] for x in logs) / n, 2),
                    "blocks": round(sum(x["blocks"] for x in logs) / n, 2),
                    "turnovers": round(sum(x["turnovers"] for x in logs) / n, 2),
                    "efficiency": round(sum(x["efficiency"] for x in logs) / n, 2),
                    "fg_pct": round(sum(x["fg_pct"] for x in logs) / n, 2),
                    "three_pt_pct": round(sum(x["three_pt_pct"] for x in logs) / n, 2),
                }
            )
        return rows

    def create_game_with_stat(self, **kwargs: Any):
        eff = compute_basketball_efficiency(
            kwargs["points"], kwargs["rebounds"], kwargs["assists"],
            kwargs["steals"], kwargs["blocks"], kwargs["fg_made"],
            kwargs["fg_attempted"], kwargs["ft_made"], kwargs["ft_attempted"],
            kwargs["turnovers"],
        )
        new_gid = len(self.games) + 1
        p = self.get_player_by_id(kwargs["player_id"])
        assert p is not None
        self.games.append(
            {
                "id": new_gid, "tournament_id": 1,
                "home_team_id": p["team_id"], "home_team_name": p["team_name"], "home_team_abbr": p["team_abbr"],
                "away_team_id": kwargs["opponent_team_id"], "away_team_name": f"Team {kwargs['opponent_team_id']}",
                "away_team_abbr": f"T{kwargs['opponent_team_id']}",
                "arena_id": 101, "arena_name": "Arena 1", "game_date": kwargs["game_date"],
                "round_number": new_gid, "home_score": kwargs["home_score"], "away_score": kwargs["away_score"],
                "status": "COMPLETED",
            }
        )
        stat = {
            "id": len(self.stats) + 1, "game_id": new_gid, "player_id": kwargs["player_id"],
            "game_date": kwargs["game_date"], "round_number": new_gid,
            "home_team_id": p["team_id"], "home_abbr": p["team_abbr"],
            "away_team_id": kwargs["opponent_team_id"], "away_abbr": f"T{kwargs['opponent_team_id']}",
            "home_score": kwargs["home_score"], "away_score": kwargs["away_score"],
            "minutes_played": kwargs["minutes_played"], "points": kwargs["points"],
            "rebounds": kwargs["rebounds"], "assists": kwargs["assists"],
            "steals": kwargs["steals"], "blocks": kwargs["blocks"], "turnovers": kwargs["turnovers"],
            "fg_made": kwargs["fg_made"], "fg_attempted": kwargs["fg_attempted"],
            "three_pm": kwargs["three_pm"], "three_pa": kwargs["three_pa"],
            "ft_made": kwargs["ft_made"], "ft_attempted": kwargs["ft_attempted"],
            "efficiency": eff, "fg_pct": 50.0, "three_pt_pct": 40.0,
        }
        self.stats.append(stat)
        return {
            "id": stat["id"], "game_id": new_gid, "player_id": kwargs["player_id"],
            "points": kwargs["points"], "rebounds": kwargs["rebounds"],
            "assists": kwargs["assists"], "efficiency": eff, "game_date": kwargs["game_date"],
        }


def test_full_gateway_auth_cache_and_dsa_pipeline() -> None:
    repo = _InMemoryBasketballRepo()
    app = create_app(repository=repo, init_db=False)  # type: ignore[arg-type]
    client = TestClient(app)

    # 1. Protected route blocks unauthenticated callers at API Gateway
    assert client.get("/api/v1/overview").status_code == 401

    # 2. Authenticate via CustomHashMap Auth Service
    login_resp = client.post("/api/v1/auth/login", json={"username": "coach", "password": "coach123"})
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Rolling Stats: first call MISS, second call HIT
    r1 = client.get("/api/v1/analytics/rolling-stats/player/1?metric=points", headers=headers)
    assert r1.status_code == 200
    assert "X-Gateway-Auth-Verify-Us" in r1.headers
    d1 = r1.json()
    assert d1["cache_status"] == "MISS"
    assert d1["aggregate"]["total"] == 60.0
    assert d1["aggregate"]["max"] == 32.0

    r2 = client.get("/api/v1/analytics/rolling-stats/player/1?metric=points", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["cache_status"] == "HIT"

    # 4. Write new box-score -> triggers LRU Cache invalidation & updates Segment Tree total
    write_resp = client.post(
        "/api/v1/games/stats",
        headers=headers,
        json={
            "player_id": 1,
            "opponent_team_id": 4,
            "game_date": "2025-11-15",
            "points": 40,
            "rebounds": 7,
            "assists": 10,
        },
    )
    assert write_resp.status_code == 200
    assert write_resp.json()["cache_invalidated"]["rolling_keys_removed"] >= 1

    r3 = client.get("/api/v1/analytics/rolling-stats/player/1?metric=points", headers=headers)
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["cache_status"] == "MISS"
    assert d3["aggregate"]["total"] == 100.0
    assert d3["aggregate"]["max"] == 40.0

    # 5. Min-Max Heap Leaderboard
    lb_resp = client.get("/api/v1/analytics/leaderboard?metric=efficiency&k=2", headers=headers)
    assert lb_resp.status_code == 200
    lb = lb_resp.json()
    assert lb["top_k"][0]["player_id"] == 1
    assert lb["bottom_k"][0]["player_id"] == 4

    # 6. Backtracking Tournament Scheduler
    sched_resp = client.post(
        "/api/v1/analytics/schedule/generate",
        headers=headers,
        json={"team_count": 4, "min_rest_days": 1, "use_pruning": True, "compare_with_naive": True},
    )
    assert sched_resp.status_code == 200
    sched = sched_resp.json()
    assert sched["success"] is True
    assert sched["constraint_violations"] == []

    # 7. Head-to-Head Matchup Graph & BFS Path
    h2h_resp = client.get("/api/v1/analytics/matchups/head-to-head?team_a=1&team_b=3", headers=headers)
    assert h2h_resp.status_code == 200
    assert len(h2h_resp.json()["transitive_win_path"]) >= 2

    # 8. Logout invalidates token in CustomHashMap
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/v1/overview", headers=headers).status_code == 401
