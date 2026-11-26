-- CourtPulse Analytics - Basketball Sports Analytics Schema (PostgreSQL 16)
-- Module: COMP50065 Data Structures & Algorithms

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(128) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'ANALYST'
        CHECK (role IN ('ADMIN', 'COACH', 'ANALYST')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS arenas (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    city VARCHAR(80) NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    abbreviation VARCHAR(8) NOT NULL UNIQUE,
    conference VARCHAR(16) NOT NULL CHECK (conference IN ('EAST', 'WEST')),
    home_arena_id INTEGER NOT NULL REFERENCES arenas(id) ON DELETE RESTRICT,
    founded_year INTEGER NOT NULL CHECK (founded_year >= 1940)
);

CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    full_name VARCHAR(100) NOT NULL,
    position VARCHAR(4) NOT NULL CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C')),
    jersey_number INTEGER NOT NULL CHECK (jersey_number BETWEEN 0 AND 99),
    height_cm INTEGER NOT NULL CHECK (height_cm BETWEEN 160 AND 240),
    age INTEGER NOT NULL CHECK (age BETWEEN 18 AND 48),
    UNIQUE (team_id, jersey_number)
);

CREATE TABLE IF NOT EXISTS tournaments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    season VARCHAR(24) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('PLANNED', 'ACTIVE', 'COMPLETED')),
    CHECK (end_date >= start_date)
);

CREATE TABLE IF NOT EXISTS games (
    id SERIAL PRIMARY KEY,
    tournament_id INTEGER NOT NULL REFERENCES tournaments(id) ON DELETE CASCADE,
    home_team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE RESTRICT,
    away_team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE RESTRICT,
    arena_id INTEGER NOT NULL REFERENCES arenas(id) ON DELETE RESTRICT,
    game_date DATE NOT NULL,
    round_number INTEGER NOT NULL CHECK (round_number >= 1),
    home_score INTEGER NOT NULL DEFAULT 0 CHECK (home_score >= 0),
    away_score INTEGER NOT NULL DEFAULT 0 CHECK (away_score >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'COMPLETED'
        CHECK (status IN ('SCHEDULED', 'COMPLETED')),
    CHECK (home_team_id <> away_team_id)
);

CREATE TABLE IF NOT EXISTS player_game_stats (
    id SERIAL PRIMARY KEY,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    minutes_played INTEGER NOT NULL CHECK (minutes_played BETWEEN 0 AND 65),
    points INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),
    rebounds INTEGER NOT NULL DEFAULT 0 CHECK (rebounds >= 0),
    assists INTEGER NOT NULL DEFAULT 0 CHECK (assists >= 0),
    steals INTEGER NOT NULL DEFAULT 0 CHECK (steals >= 0),
    blocks INTEGER NOT NULL DEFAULT 0 CHECK (blocks >= 0),
    turnovers INTEGER NOT NULL DEFAULT 0 CHECK (turnovers >= 0),
    fg_made INTEGER NOT NULL DEFAULT 0 CHECK (fg_made >= 0),
    fg_attempted INTEGER NOT NULL DEFAULT 0 CHECK (fg_attempted >= fg_made),
    three_pm INTEGER NOT NULL DEFAULT 0 CHECK (three_pm >= 0),
    three_pa INTEGER NOT NULL DEFAULT 0 CHECK (three_pa >= three_pm),
    ft_made INTEGER NOT NULL DEFAULT 0 CHECK (ft_made >= 0),
    ft_attempted INTEGER NOT NULL DEFAULT 0 CHECK (ft_attempted >= ft_made),
    efficiency NUMERIC(6, 2) NOT NULL DEFAULT 0.00,
    UNIQUE (game_id, player_id)
);

-- B-Tree Indexes aligned with analytical query patterns
CREATE INDEX IF NOT EXISTS idx_games_date ON games(game_date);
CREATE INDEX IF NOT EXISTS idx_games_tournament_round ON games(tournament_id, round_number);
CREATE INDEX IF NOT EXISTS idx_games_matchup ON games(home_team_id, away_team_id);
CREATE INDEX IF NOT EXISTS idx_pgs_player_game ON player_game_stats(player_id, game_id);
CREATE INDEX IF NOT EXISTS idx_pgs_game ON player_game_stats(game_id);
CREATE INDEX IF NOT EXISTS idx_players_team_pos ON players(team_id, position);
