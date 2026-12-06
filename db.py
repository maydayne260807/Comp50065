"""Simplified PostgreSQL database layer for CourtPulse Analytics (4 tables)."""

from __future__ import annotations

import hashlib
import os
import random
import secrets
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv(Path(__file__).resolve().parent / ".env")

TEAMS_DATA = [
    ("Metro Skyline", "SKY"),
    ("Boston Harbor Hawks", "BHH"),
    ("Chicago Lakefront", "CLB"),
    ("Pacific Wave", "PAC"),
    ("Denver Summit", "DEN"),
    ("Miami Tropics", "MIA"),
]

PLAYERS_PER_TEAM = [
    ("Marcus Vance", "PG"), ("Jalen Brooks", "SG"), ("Luka Kovacs", "SF"), ("Darius Holt", "PF"), ("Victor Okafor", "C"),
    ("Tyrese Cole", "PG"), ("Devin Mercer", "SG"), ("Caleb Ross", "SF"), ("Isaiah Grant", "PF"), ("Nikola Petrov", "C"),
    ("Malik Hayes", "PG"), ("Jordan Reed", "SG"), ("Noah Sterling", "SF"), ("Tyson Bell", "PF"), ("Andre Silva", "C"),
    ("Kieran Shaw", "PG"), ("Xavier Cruz", "SG"), ("Mateo Vargas", "SF"), ("Soren Lind", "PF"), ("Dante Fox", "C"),
    ("Quentin Ward", "PG"), ("Tariq Ali", "SG"), ("Elijah Price", "SF"), ("Gavin Pierce", "PF"), ("Julian Tate", "C"),
    ("Kendall Moss", "PG"), ("Declan Boyd", "SG"), ("Micah Drake", "SF"), ("Rohan Patel", "PF"), ("Zion Nash", "C"),
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(128) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'COACH'
);

CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    abbreviation VARCHAR(8) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    full_name VARCHAR(80) NOT NULL,
    position VARCHAR(4) NOT NULL CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C'))
);

CREATE TABLE IF NOT EXISTS game_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    game_date DATE NOT NULL,
    opponent VARCHAR(16) NOT NULL,
    points INTEGER NOT NULL CHECK (points >= 0),
    rebounds INTEGER NOT NULL CHECK (rebounds >= 0),
    assists INTEGER NOT NULL CHECK (assists >= 0)
);

CREATE INDEX IF NOT EXISTS idx_game_stats_player_date ON game_stats(player_id, game_date);
"""


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash password with SHA-256 + random salt."""
    s = salt or secrets.token_hex(8)
    digest = hashlib.sha256(f"{s}:{password}".encode("utf-8")).hexdigest()
    return f"{s}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Check plaintext password against stored salted SHA-256 hash."""
    if "$" not in stored_hash:
        return False
    salt, expected = stored_hash.split("$", 1)
    candidate = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return secrets.compare_digest(candidate, expected)


def get_connection() -> psycopg.Connection:
    """Open a PostgreSQL connection using DATABASE_URL (cloud) or local .env fields."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        return psycopg.connect(database_url, row_factory=dict_row)

    dsn = (
        f"host={os.getenv('DB_HOST', 'localhost')} "
        f"port={os.getenv('DB_PORT', '5432')} "
        f"dbname={os.getenv('DB_NAME', 'courtpulse_db')} "
        f"user={os.getenv('DB_USER', 'postgres')} "
        f"password={os.getenv('DB_PASSWORD', 'postgres')}"
    )
    return psycopg.connect(dsn, row_factory=dict_row)


def init_and_seed_db(reset: bool = False) -> dict[str, int]:
    """Create the 4 simplified tables and insert sample basketball data if empty."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            if reset:
                cur.execute(
                    "DROP TABLE IF EXISTS player_game_stats, games, tournaments, "
                    "game_stats, players, teams, arenas, users CASCADE;"
                )
            cur.execute(SCHEMA_SQL)

            # Seed demo users
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            if int(cur.fetchone()["cnt"]) == 0:
                for uname, pwd, role in [("coach", "coach123", "COACH"), ("admin", "admin123", "ADMIN")]:
                    cur.execute(
                        "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
                        (uname, hash_password(pwd), role),
                    )

            # Seed teams, players, and game_stats
            cur.execute("SELECT COUNT(*) AS cnt FROM teams")
            if int(cur.fetchone()["cnt"]) == 0:
                rng = random.Random(2026)

                team_ids: list[int] = []
                team_abbrs: dict[int, str] = {}
                for name, abbr in TEAMS_DATA:
                    cur.execute(
                        "INSERT INTO teams (name, abbreviation) VALUES (%s, %s) RETURNING id",
                        (name, abbr),
                    )
                    tid = int(cur.fetchone()["id"])
                    team_ids.append(tid)
                    team_abbrs[tid] = abbr

                start_date = date(2025, 10, 20)
                for idx, (full_name, pos) in enumerate(PLAYERS_PER_TEAM):
                    tid = team_ids[idx // 5]
                    cur.execute(
                        "INSERT INTO players (team_id, full_name, position) VALUES (%s, %s, %s) RETURNING id",
                        (tid, full_name, pos),
                    )
                    pid = int(cur.fetchone()["id"])

                    pts_base = {"PG": 18, "SG": 21, "SF": 19, "PF": 16, "C": 15}[pos] + rng.randint(-5, 8)
                    reb_base = {"PG": 4, "SG": 4, "SF": 6, "PF": 9, "C": 11}[pos] + rng.randint(-1, 3)
                    ast_base = {"PG": 8, "SG": 4, "SF": 3, "PF": 2, "C": 2}[pos] + rng.randint(-1, 3)

                    opponents = [a for k, a in team_abbrs.items() if k != tid]
                    for g in range(10):
                        g_date = start_date + timedelta(days=g * 4)
                        pts = max(2, pts_base + rng.randint(-8, 12))
                        reb = max(0, reb_base + rng.randint(-3, 5))
                        ast = max(0, ast_base + rng.randint(-3, 5))
                        cur.execute(
                            """
                            INSERT INTO game_stats (player_id, game_date, opponent, points, rebounds, assists)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (pid, g_date, opponents[g % len(opponents)], pts, reb, ast),
                        )

            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM users) AS users,
                    (SELECT COUNT(*) FROM teams) AS teams,
                    (SELECT COUNT(*) FROM players) AS players,
                    (SELECT COUNT(*) FROM game_stats) AS game_stats
                """
            )
            counts = {k: int(v) for k, v in cur.fetchone().items()}
        conn.commit()
    return counts


# ------------------------------------------------------------------
# Authentication Queries
# ------------------------------------------------------------------
def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    """Verify username and password against PostgreSQL users table."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash, role FROM users WHERE username = %s",
                (username.strip(),),
            )
            user = cur.fetchone()
            if user and verify_password(password, str(user["password_hash"])):
                return {"id": user["id"], "username": user["username"], "role": user["role"]}
            return None


def register_user(username: str, password: str, role: str = "COACH") -> dict[str, Any]:
    """Register a new account in PostgreSQL."""
    clean_user = username.strip()
    if len(clean_user) < 3 or len(password) < 4:
        raise ValueError("Username must be >= 3 chars and password >= 4 chars.")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE username = %s", (clean_user,))
            if cur.fetchone():
                raise ValueError(f"Username '{clean_user}' already exists.")
            cur.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING id, username, role",
                (clean_user, hash_password(password), role),
            )
            user = cur.fetchone()
        conn.commit()
    assert user is not None
    return dict(user)


# ------------------------------------------------------------------
# Basketball Data Queries
# ------------------------------------------------------------------
def get_teams() -> list[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, abbreviation FROM teams ORDER BY id")
            return list(cur.fetchall())


def get_players() -> list[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.id, p.full_name, p.position, t.name AS team_name, t.abbreviation AS team_abbr
                FROM players p
                JOIN teams t ON t.id = p.team_id
                ORDER BY p.id
                """
            )
            return list(cur.fetchall())


def get_player_games(player_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, game_date, opponent, points, rebounds, assists
                FROM game_stats
                WHERE player_id = %s
                ORDER BY game_date ASC, id ASC
                """,
                (player_id,),
            )
            return list(cur.fetchall())


def get_player_averages(position: str = "ALL") -> list[dict[str, Any]]:
    where_sql = "WHERE p.position = %s" if position != "ALL" else ""
    params = (position,) if position != "ALL" else ()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT p.id AS player_id, p.full_name, p.position, t.abbreviation AS team_abbr,
                       COUNT(g.id)::INTEGER AS games,
                       ROUND(AVG(g.points)::NUMERIC, 2)::DOUBLE PRECISION AS points,
                       ROUND(AVG(g.rebounds)::NUMERIC, 2)::DOUBLE PRECISION AS rebounds,
                       ROUND(AVG(g.assists)::NUMERIC, 2)::DOUBLE PRECISION AS assists
                FROM players p
                JOIN teams t ON t.id = p.team_id
                JOIN game_stats g ON g.player_id = p.id
                {where_sql}
                GROUP BY p.id, p.full_name, p.position, t.abbreviation
                ORDER BY p.id
                """,
                params,
            )
            return list(cur.fetchall())


def add_game_stat(
    player_id: int, game_date: date, opponent: str, points: int, rebounds: int, assists: int
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO game_stats (player_id, game_date, opponent, points, rebounds, assists)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (player_id, game_date, opponent, points, rebounds, assists),
            )
        conn.commit()


if __name__ == "__main__":
    print("Database ready:", init_and_seed_db(reset=True))
