"""Deterministic basketball dataset seeder for PostgreSQL 16.

Populates:
- 3 demo accounts (admin/admin123, coach/coach123, analyst/analyst123)
- 12 arenas & 12 basketball teams (6 EAST, 6 WEST)
- 144 players (12 per team across PG, SG, SF, PF, C)
- 1 tournament with 132 completed double round-robin games
- 2,640 realistic player box-score records with position-specific distributions
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from backend.db.connection import DatabaseManager, db_manager
from backend.db.repositories import compute_basketball_efficiency, hash_password

TEAMS_SEED = [
    ("Metro Skyline", "SKY", "EAST", "Skyline Dome", "New York", 19812, 1968),
    ("Boston Harbor Hawks", "BHH", "EAST", "Harbor Garden", "Boston", 19156, 1954),
    ("Chicago Lakefront Bulls", "CLB", "EAST", "Lakefront Center", "Chicago", 20917, 1966),
    ("Miami Tropics", "MIA", "EAST", "Bayfront Arena", "Miami", 19600, 1988),
    ("Atlanta Peachtree", "ATL", "EAST", "Peachtree Coliseum", "Atlanta", 18118, 1972),
    ("Toronto North Stars", "TNS", "EAST", "Maple Court Arena", "Toronto", 19800, 1995),
    ("Pacific Wave", "PAC", "WEST", "Oceanic Forum", "Los Angeles", 19068, 1960),
    ("Bay Area Comets", "BAC", "WEST", "Golden Pier Center", "San Francisco", 18064, 1962),
    ("Denver Summit", "DEN", "WEST", "Altitude Arena", "Denver", 19520, 1976),
    ("Dallas Lone Rangers", "DLR", "WEST", "Starlight Pavilion", "Dallas", 19200, 1980),
    ("Phoenix Solar Flare", "PHX", "WEST", "Desert Sun Center", "Phoenix", 17071, 1968),
    ("Seattle Emerald Reign", "SEA", "WEST", "Rainier Arena", "Seattle", 18300, 1967),
]

FIRST_NAMES = [
    "Marcus", "Jalen", "Devin", "Luka", "Caleb", "Darius", "Tyrese", "Isaiah",
    "Malik", "Noah", "Kieran", "Xavier", "Jordan", "Cameron", "Tyson", "Andre",
    "Victor", "Mateo", "Nikola", "Soren", "Dante", "Quentin", "Tariq", "Elijah",
    "Braxton", "Gavin", "Julian", "Kendall", "Rohan", "Declan", "Zion", "Micah",
]

LAST_NAMES = [
    "Vance", "Mercer", "Sterling", "Kovacs", "Delgado", "Thornton", "Brooks",
    "alvarez", "Holloway", "Caldwell", "Sato", "Petrov", "Whitaker", "Monroe",
    "Bautista", "Harrington", "Okafor", "Lindqvist", "Redmond", "Gallagher",
    "Simmons", "Chambers", "Fletcher", "Vargas", "Donovan", "Prescott",
    "Nakamura", "Keller", "Benson", "Kowalski", "Morales", "Hawkins",
]

POSITIONS_ROSTER = ["PG", "SG", "SF", "PF", "C", "PG", "SG", "SF", "PF", "C", "SG", "PF"]

# Position stat baselines: (pts_mean, reb_mean, ast_mean, stl_mean, blk_mean, height_range)
POSITION_PROFILES = {
    "PG": (16.5, 4.0, 7.2, 1.5, 0.3, (183, 196)),
    "SG": (17.8, 4.5, 3.8, 1.2, 0.5, (191, 201)),
    "SF": (16.2, 6.2, 3.4, 1.1, 0.8, (198, 208)),
    "PF": (14.8, 8.4, 2.4, 0.8, 1.2, (203, 212)),
    "C": (13.6, 10.6, 2.0, 0.6, 2.0, (208, 222)),
}


def _generate_circle_method_rounds(team_ids: list[int]) -> list[list[tuple[int, int]]]:
    """Generate a balanced single round-robin schedule using the circle method."""
    n = len(team_ids)
    rotating = list(team_ids)
    rounds: list[list[tuple[int, int]]] = []
    for r in range(n - 1):
        pairs: list[tuple[int, int]] = []
        for i in range(n // 2):
            t1, t2 = rotating[i], rotating[n - 1 - i]
            if r % 2 == 0:
                pairs.append((t1, t2))
            else:
                pairs.append((t2, t1))
        rounds.append(pairs)
        rotating = [rotating[0]] + [rotating[-1]] + rotating[1:-1]
    return rounds


def seed_database(manager: DatabaseManager | None = None, force_reset: bool = False) -> dict[str, int]:
    """Apply migrations and populate realistic basketball data if tables are empty."""
    db = manager or db_manager
    db.apply_migrations()

    with db.connection() as conn:
        with conn.cursor() as cur:
            if force_reset:
                cur.execute(
                    """
                    TRUNCATE TABLE player_game_stats, games, tournaments, players, teams, arenas, users
                    RESTART IDENTITY CASCADE
                    """
                )

            cur.execute("SELECT COUNT(*) AS cnt FROM teams")
            existing_teams = int(cur.fetchone()["cnt"])
            if existing_teams > 0:
                cur.execute(
                    """
                    SELECT
                        (SELECT COUNT(*) FROM users) AS users,
                        (SELECT COUNT(*) FROM teams) AS teams,
                        (SELECT COUNT(*) FROM players) AS players,
                        (SELECT COUNT(*) FROM games) AS games,
                        (SELECT COUNT(*) FROM player_game_stats) AS player_game_stats
                    """
                )
                return {k: int(v) for k, v in cur.fetchone().items()}

            rng = random.Random(2026)

            # 1. Seed demo users
            demo_users = [
                ("admin", "admin@courtpulse.local", "admin123", "ADMIN"),
                ("coach", "coach@courtpulse.local", "coach123", "COACH"),
                ("analyst", "analyst@courtpulse.local", "analyst123", "ANALYST"),
            ]
            for username, email, pw, role in demo_users:
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (username) DO NOTHING
                    """,
                    (username, email, hash_password(pw), role),
                )

            # 2. Seed arenas & teams
            team_ids: list[int] = []
            team_home_arena: dict[int, int] = {}
            team_strength: dict[int, float] = {}
            for idx, (t_name, abbr, conf, arena_name, city, cap, founded) in enumerate(TEAMS_SEED):
                cur.execute(
                    """
                    INSERT INTO arenas (name, city, capacity)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (arena_name, city, cap),
                )
                arena_id = int(cur.fetchone()["id"])

                cur.execute(
                    """
                    INSERT INTO teams (name, abbreviation, conference, home_arena_id, founded_year)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (t_name, abbr, conf, arena_id, founded),
                )
                team_id = int(cur.fetchone()["id"])
                team_ids.append(team_id)
                team_home_arena[team_id] = arena_id
                # Spread team skill cleanly from contender (1.16) to rebuilding (0.86)
                team_strength[team_id] = round(1.15 - (idx * 0.025) + rng.uniform(-0.03, 0.03), 3)

            # 3. Seed 144 players (12 per team)
            team_players: dict[int, list[tuple[int, str, float]]] = {tid: [] for tid in team_ids}
            used_names: set[str] = set()
            for tid in team_ids:
                jerseys = rng.sample(range(0, 56), 12)
                for slot_idx, pos in enumerate(POSITIONS_ROSTER):
                    while True:
                        full_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES).capitalize()}"
                        if full_name not in used_names:
                            used_names.add(full_name)
                            break
                    h_min, h_max = POSITION_PROFILES[pos][5]
                    height_cm = rng.randint(h_min, h_max)
                    age = rng.randint(19, 36)
                    # Starters (first 5 slots) have higher skill multiplier than bench
                    tier_boost = 1.28 if slot_idx < 2 else (1.06 if slot_idx < 5 else 0.72)
                    skill = round(tier_boost * rng.uniform(0.88, 1.15), 3)

                    cur.execute(
                        """
                        INSERT INTO players (team_id, full_name, position, jersey_number, height_cm, age)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (tid, full_name, pos, jerseys[slot_idx], height_cm, age),
                    )
                    pid = int(cur.fetchone()["id"])
                    team_players[tid].append((pid, pos, skill))

            # 4. Seed tournament & 132 double round-robin games (22 rounds * 6 games)
            first_half = _generate_circle_method_rounds(team_ids)
            second_half = [[(away, home) for home, away in rnd] for rnd in first_half]
            all_rounds = first_half + second_half

            start_dt = date(2025, 10, 22)
            end_dt = start_dt + timedelta(days=len(all_rounds) * 3)
            cur.execute(
                """
                INSERT INTO tournaments (name, season, start_date, end_date, status)
                VALUES (%s, %s, %s, %s, 'ACTIVE')
                RETURNING id
                """,
                ("CourtPulse Pro Basketball League", "2025-26", start_dt, end_dt),
            )
            tournament_id = int(cur.fetchone()["id"])

            total_games = 0
            total_stats = 0

            for round_idx, pairs in enumerate(all_rounds, start=1):
                game_day = start_dt + timedelta(days=(round_idx - 1) * 3)
                for home_id, away_id in pairs:
                    cur.execute(
                        """
                        INSERT INTO games (
                            tournament_id, home_team_id, away_team_id, arena_id,
                            game_date, round_number, home_score, away_score, status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, 0, 0, 'COMPLETED')
                        RETURNING id
                        """,
                        (
                            tournament_id,
                            home_id,
                            away_id,
                            team_home_arena[home_id],
                            game_day,
                            round_idx,
                        ),
                    )
                    game_id = int(cur.fetchone()["id"])
                    total_games += 1

                    scores = {}
                    for tid, is_home in ((home_id, True), (away_id, False)):
                        home_edge = 1.04 if is_home else 0.98
                        t_factor = team_strength[tid] * home_edge
                        team_total_pts = 0
                        # Active 10-man rotation per game (5 starters + 5 bench)
                        rotation = team_players[tid][:10]
                        for slot_idx, (pid, pos, skill) in enumerate(rotation):
                            pts_m, reb_m, ast_m, stl_m, blk_m, _ = POSITION_PROFILES[pos]
                            mins = rng.randint(28, 38) if slot_idx < 5 else rng.randint(12, 22)
                            form = rng.gauss(1.0, 0.22)
                            scale = max(0.35, skill * t_factor * form * (mins / 30.0))

                            fg_att = max(2, int(round(rng.gauss(11.5 * scale, 2.6))))
                            fg_pct = min(0.72, max(0.24, rng.gauss(0.47 if pos != "C" else 0.56, 0.08)))
                            fg_made = min(fg_att, max(0, int(round(fg_att * fg_pct))))

                            three_share = 0.42 if pos in ("PG", "SG", "SF") else (0.22 if pos == "PF" else 0.06)
                            three_pa = min(fg_att, max(0, int(round(fg_att * three_share))))
                            three_pm = min(
                                three_pa,
                                fg_made,
                                max(0, int(round(three_pa * rng.uniform(0.22, 0.48)))),
                            )

                            ft_att = max(0, int(round(rng.gauss(3.2 * scale, 1.8))))
                            ft_made = min(ft_att, max(0, int(round(ft_att * rng.uniform(0.65, 0.92)))))

                            points = (fg_made - three_pm) * 2 + three_pm * 3 + ft_made
                            rebounds = max(0, int(round(rng.gauss(reb_m * scale * 0.85, 2.2))))
                            assists = max(0, int(round(rng.gauss(ast_m * scale * 0.85, 1.9))))
                            steals = max(0, int(round(rng.gauss(stl_m * scale * 0.75, 0.9))))
                            blocks = max(0, int(round(rng.gauss(blk_m * scale * 0.75, 0.8))))
                            turnovers = max(0, int(round(rng.gauss(1.9 * (mins / 28.0), 1.1))))

                            eff = compute_basketball_efficiency(
                                points, rebounds, assists, steals, blocks,
                                fg_made, fg_att, ft_made, ft_att, turnovers,
                            )

                            cur.execute(
                                """
                                INSERT INTO player_game_stats (
                                    game_id, player_id, minutes_played, points, rebounds, assists,
                                    steals, blocks, turnovers, fg_made, fg_attempted,
                                    three_pm, three_pa, ft_made, ft_attempted, efficiency
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                """,
                                (
                                    game_id, pid, mins, points, rebounds, assists,
                                    steals, blocks, turnovers, fg_made, fg_att,
                                    three_pm, three_pa, ft_made, ft_att, eff,
                                ),
                            )
                            team_total_pts += points
                            total_stats += 1
                        scores[tid] = team_total_pts

                    # Basketball games cannot end in a tie; break tie in OT
                    if scores[home_id] == scores[away_id]:
                        scores[home_id] += rng.choice([2, 3, 4])

                    cur.execute(
                        "UPDATE games SET home_score = %s, away_score = %s WHERE id = %s",
                        (scores[home_id], scores[away_id], game_id),
                    )

            return {
                "users": len(demo_users),
                "teams": len(team_ids),
                "players": sum(len(v) for v in team_players.values()),
                "games": total_games,
                "player_game_stats": total_stats,
            }


if __name__ == "__main__":
    try:
        summary = seed_database()
        print("Seed completed:", summary)
    finally:
        db_manager.close()
