"""PostgreSQL repository queries and security/domain helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import date
from typing import Any

from backend.db.connection import DatabaseManager, db_manager


def compute_basketball_efficiency(
    points: int,
    rebounds: int,
    assists: int,
    steals: int,
    blocks: int,
    fg_made: int,
    fg_attempted: int,
    ft_made: int,
    ft_attempted: int,
    turnovers: int,
) -> float:
    """Compute standard NBA Player Efficiency (EFF) formula.

    EFF = PTS + REB + AST + STL + BLK - (FGA - FGM) - (FTA - FTM) - TOV
    """
    missed_fg = max(0, fg_attempted - fg_made)
    missed_ft = max(0, ft_attempted - ft_made)
    return float(
        points + rebounds + assists + steals + blocks - missed_fg - missed_ft - turnovers
    )


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), actual_salt.encode("utf-8"), 120_000
    ).hex()
    return f"pbkdf2_sha256${actual_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt, expected_digest = parts
    candidate = hash_password(password, salt=salt).split("$")[2]
    return hmac.compare_digest(candidate, expected_digest)


class BasketballRepository:
    """Data access repository backed by PostgreSQL."""

    def __init__(self, manager: DatabaseManager | None = None) -> None:
        self._db = manager or db_manager

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, username, email, password_hash, role, created_at
                    FROM users
                    WHERE username = %s
                    """,
                    (username,),
                )
                return cur.fetchone()

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, username, email, role, created_at
                    FROM users
                    WHERE id = %s
                    """,
                    (user_id,),
                )
                return cur.fetchone()

    def create_user(
        self, username: str, email: str, password: str, role: str = "ANALYST"
    ) -> dict[str, Any]:
        pw_hash = hash_password(password)
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, username, email, role, created_at
                    """,
                    (username, email, pw_hash, role.upper()),
                )
                row = cur.fetchone()
                assert row is not None
                return row

    # ------------------------------------------------------------------
    # Overview & Core Entities
    # ------------------------------------------------------------------
    def get_overview_counts(self) -> dict[str, int]:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        (SELECT COUNT(*) FROM arenas) AS arenas,
                        (SELECT COUNT(*) FROM teams) AS teams,
                        (SELECT COUNT(*) FROM players) AS players,
                        (SELECT COUNT(*) FROM tournaments) AS tournaments,
                        (SELECT COUNT(*) FROM games) AS games,
                        (SELECT COUNT(*) FROM player_game_stats) AS player_game_stats
                    """
                )
                row = cur.fetchone()
                return {k: int(v) for k, v in (row or {}).items()}

    def list_arenas(self) -> list[dict[str, Any]]:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, name, city, capacity FROM arenas ORDER BY id")
                return list(cur.fetchall())

    def list_teams(self) -> list[dict[str, Any]]:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT t.id, t.name, t.abbreviation, t.conference,
                           t.home_arena_id, a.name AS arena_name, a.city,
                           t.founded_year
                    FROM teams t
                    JOIN arenas a ON a.id = t.home_arena_id
                    ORDER BY t.id
                    """
                )
                return list(cur.fetchall())

    def list_players(
        self, team_id: int | None = None, position: str | None = None
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if team_id is not None:
            clauses.append("p.team_id = %s")
            params.append(team_id)
        if position and position.upper() != "ALL":
            clauses.append("p.position = %s")
            params.append(position.upper())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    SELECT p.id, p.team_id, t.name AS team_name, t.abbreviation AS team_abbr,
                           p.full_name, p.position, p.jersey_number, p.height_cm, p.age
                    FROM players p
                    JOIN teams t ON t.id = p.team_id
                    {where_sql}
                    ORDER BY p.id
                    """,
                    params,
                )
                return list(cur.fetchall())

    def get_player_by_id(self, player_id: int) -> dict[str, Any] | None:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.id, p.team_id, t.name AS team_name, t.abbreviation AS team_abbr,
                           p.full_name, p.position, p.jersey_number, p.height_cm, p.age
                    FROM players p
                    JOIN teams t ON t.id = p.team_id
                    WHERE p.id = %s
                    """,
                    (player_id,),
                )
                return cur.fetchone()

    def list_tournaments(self) -> list[dict[str, Any]]:
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, name, season, start_date, end_date, status
                    FROM tournaments
                    ORDER BY id DESC
                    """
                )
                return list(cur.fetchall())

    def list_games(
        self, tournament_id: int | None = None, status: str | None = None
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if tournament_id is not None:
            clauses.append("g.tournament_id = %s")
            params.append(tournament_id)
        if status:
            clauses.append("g.status = %s")
            params.append(status.upper())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    SELECT g.id, g.tournament_id, g.home_team_id, ht.name AS home_team_name,
                           ht.abbreviation AS home_team_abbr,
                           g.away_team_id, at.name AS away_team_name,
                           at.abbreviation AS away_team_abbr,
                           g.arena_id, a.name AS arena_name,
                           g.game_date, g.round_number,
                           g.home_score, g.away_score, g.status
                    FROM games g
                    JOIN teams ht ON ht.id = g.home_team_id
                    JOIN teams at ON at.id = g.away_team_id
                    JOIN arenas a ON a.id = g.arena_id
                    {where_sql}
                    ORDER BY g.game_date ASC, g.id ASC
                    """,
                    params,
                )
                return list(cur.fetchall())

    # ------------------------------------------------------------------
    # Analytics Data Loaders
    # ------------------------------------------------------------------
    def get_player_game_logs(self, player_id: int) -> list[dict[str, Any]]:
        """Return chronological game logs for a player (sorted by game_date ASC)."""
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT pgs.id, pgs.game_id, g.game_date, g.round_number,
                           g.home_team_id, ht.abbreviation AS home_abbr,
                           g.away_team_id, at.abbreviation AS away_abbr,
                           g.home_score, g.away_score,
                           pgs.minutes_played, pgs.points, pgs.rebounds, pgs.assists,
                           pgs.steals, pgs.blocks, pgs.turnovers,
                           pgs.fg_made, pgs.fg_attempted,
                           pgs.three_pm, pgs.three_pa,
                           pgs.ft_made, pgs.ft_attempted,
                           CAST(pgs.efficiency AS DOUBLE PRECISION) AS efficiency,
                           CASE
                               WHEN pgs.fg_attempted > 0
                               THEN ROUND((pgs.fg_made::NUMERIC / pgs.fg_attempted) * 100, 2)::DOUBLE PRECISION
                               ELSE 0.0
                           END AS fg_pct,
                           CASE
                               WHEN pgs.three_pa > 0
                               THEN ROUND((pgs.three_pm::NUMERIC / pgs.three_pa) * 100, 2)::DOUBLE PRECISION
                               ELSE 0.0
                           END AS three_pt_pct
                    FROM player_game_stats pgs
                    JOIN games g ON g.id = pgs.game_id
                    JOIN teams ht ON ht.id = g.home_team_id
                    JOIN teams at ON at.id = g.away_team_id
                    WHERE pgs.player_id = %s
                    ORDER BY g.game_date ASC, g.id ASC
                    """,
                    (player_id,),
                )
                return list(cur.fetchall())

    def get_player_aggregated_metrics(
        self, position: str | None = None
    ) -> list[dict[str, Any]]:
        """Aggregate per-game averages for every player to feed MinMaxHeap."""
        where_sql = ""
        params: list[Any] = []
        if position and position.upper() != "ALL":
            where_sql = "WHERE p.position = %s"
            params.append(position.upper())

        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    SELECT p.id AS player_id,
                           p.full_name,
                           p.position,
                           p.jersey_number,
                           t.id AS team_id,
                           t.name AS team_name,
                           t.abbreviation AS team_abbr,
                           COUNT(pgs.id)::INTEGER AS games_played,
                           ROUND(AVG(pgs.points)::NUMERIC, 2)::DOUBLE PRECISION AS points,
                           ROUND(AVG(pgs.rebounds)::NUMERIC, 2)::DOUBLE PRECISION AS rebounds,
                           ROUND(AVG(pgs.assists)::NUMERIC, 2)::DOUBLE PRECISION AS assists,
                           ROUND(AVG(pgs.steals)::NUMERIC, 2)::DOUBLE PRECISION AS steals,
                           ROUND(AVG(pgs.blocks)::NUMERIC, 2)::DOUBLE PRECISION AS blocks,
                           ROUND(AVG(pgs.turnovers)::NUMERIC, 2)::DOUBLE PRECISION AS turnovers,
                           ROUND(AVG(pgs.efficiency)::NUMERIC, 2)::DOUBLE PRECISION AS efficiency,
                           CASE
                               WHEN SUM(pgs.fg_attempted) > 0
                               THEN ROUND((SUM(pgs.fg_made)::NUMERIC / SUM(pgs.fg_attempted)) * 100, 2)::DOUBLE PRECISION
                               ELSE 0.0
                           END AS fg_pct,
                           CASE
                               WHEN SUM(pgs.three_pa) > 0
                               THEN ROUND((SUM(pgs.three_pm)::NUMERIC / SUM(pgs.three_pa)) * 100, 2)::DOUBLE PRECISION
                               ELSE 0.0
                           END AS three_pt_pct
                    FROM players p
                    JOIN teams t ON t.id = p.team_id
                    JOIN player_game_stats pgs ON pgs.player_id = p.id
                    {where_sql}
                    GROUP BY p.id, p.full_name, p.position, p.jersey_number, t.id, t.name, t.abbreviation
                    HAVING COUNT(pgs.id) > 0
                    ORDER BY p.id
                    """,
                    params,
                )
                return list(cur.fetchall())

    # ------------------------------------------------------------------
    # Write Operations (Trigger In-Memory Sync & LRU Invalidation)
    # ------------------------------------------------------------------
    def create_game_with_stat(
        self,
        player_id: int,
        opponent_team_id: int,
        game_date: date,
        points: int,
        rebounds: int,
        assists: int,
        steals: int,
        blocks: int,
        turnovers: int,
        fg_made: int,
        fg_attempted: int,
        three_pm: int,
        three_pa: int,
        ft_made: int,
        ft_attempted: int,
        minutes_played: int = 32,
        home_score: int = 108,
        away_score: int = 102,
    ) -> dict[str, Any]:
        """Insert a completed game and a player box-score record transactionally."""
        eff = compute_basketball_efficiency(
            points=points,
            rebounds=rebounds,
            assists=assists,
            steals=steals,
            blocks=blocks,
            fg_made=fg_made,
            fg_attempted=fg_attempted,
            ft_made=ft_made,
            ft_attempted=ft_attempted,
            turnovers=turnovers,
        )
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.team_id, t.home_arena_id
                    FROM players p
                    JOIN teams t ON t.id = p.team_id
                    WHERE p.id = %s
                    """,
                    (player_id,),
                )
                player_row = cur.fetchone()
                if not player_row:
                    raise ValueError(f"Player {player_id} not found")
                home_team_id = int(player_row["team_id"])
                arena_id = int(player_row["home_arena_id"])
                if home_team_id == opponent_team_id:
                    raise ValueError("Opponent team must differ from player's team")

                cur.execute(
                    "SELECT id FROM tournaments ORDER BY id ASC LIMIT 1"
                )
                t_row = cur.fetchone()
                if not t_row:
                    raise ValueError("No tournament found in database")
                tournament_id = int(t_row["id"])

                cur.execute(
                    "SELECT COALESCE(MAX(round_number), 0) + 1 AS next_round FROM games WHERE tournament_id = %s",
                    (tournament_id,),
                )
                next_round = int(cur.fetchone()["next_round"])

                cur.execute(
                    """
                    INSERT INTO games (
                        tournament_id, home_team_id, away_team_id, arena_id,
                        game_date, round_number, home_score, away_score, status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'COMPLETED')
                    RETURNING id
                    """,
                    (
                        tournament_id,
                        home_team_id,
                        opponent_team_id,
                        arena_id,
                        game_date,
                        next_round,
                        home_score,
                        away_score,
                    ),
                )
                game_id = int(cur.fetchone()["id"])

                cur.execute(
                    """
                    INSERT INTO player_game_stats (
                        game_id, player_id, minutes_played, points, rebounds, assists,
                        steals, blocks, turnovers, fg_made, fg_attempted,
                        three_pm, three_pa, ft_made, ft_attempted, efficiency
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id, game_id, player_id, points, rebounds, assists,
                              CAST(efficiency AS DOUBLE PRECISION) AS efficiency
                    """,
                    (
                        game_id,
                        player_id,
                        minutes_played,
                        points,
                        rebounds,
                        assists,
                        steals,
                        blocks,
                        turnovers,
                        fg_made,
                        fg_attempted,
                        three_pm,
                        three_pa,
                        ft_made,
                        ft_attempted,
                        eff,
                    ),
                )
                stat_row = cur.fetchone()
                assert stat_row is not None
                stat_row["game_date"] = game_date
                return stat_row

    def save_generated_tournament_schedule(
        self,
        name: str,
        season: str,
        start_date: date,
        end_date: date,
        fixtures: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Persist a backtracking-generated schedule as a new tournament."""
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tournaments (name, season, start_date, end_date, status)
                    VALUES (%s, %s, %s, %s, 'PLANNED')
                    RETURNING id, name, season, start_date, end_date, status
                    """,
                    (name, season, start_date, end_date),
                )
                tournament = cur.fetchone()
                assert tournament is not None
                t_id = int(tournament["id"])

                for fx in fixtures:
                    cur.execute(
                        """
                        INSERT INTO games (
                            tournament_id, home_team_id, away_team_id, arena_id,
                            game_date, round_number, home_score, away_score, status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, 0, 0, 'SCHEDULED')
                        """,
                        (
                            t_id,
                            fx["home_team_id"],
                            fx["away_team_id"],
                            fx["arena_id"],
                            fx["game_date"],
                            fx["round_number"],
                        ),
                    )
                tournament["fixtures_saved"] = len(fixtures)
                return tournament
