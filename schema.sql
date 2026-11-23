-- Table 1: Era-Adjusted Team Power Ratings
CREATE TABLE IF NOT EXISTS team_power_ratings (
    year INTEGER NOT NULL,
    team TEXT NOT NULL,
    conference TEXT,
    sp_overall REAL,
    sp_offense REAL,
    sp_defense REAL,
    margin REAL,
    z_off REAL,
    z_def REAL,
    z_mov REAL,
    composite_z REAL,
    power_rating REAL NOT NULL,
    team_season TEXT NOT NULL UNIQUE,
    PRIMARY KEY (year, team)
);

-- Table 2: Historical FBS Regular Season Games
CREATE TABLE IF NOT EXISTS games (
    game_id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    week INTEGER NOT NULL,
    home_team TEXT NOT NULL,
    home_conf TEXT,
    home_points INTEGER,
    away_team TEXT NOT NULL,
    away_conf TEXT,
    away_points INTEGER,
    neutral_site INTEGER DEFAULT 0
);

-- Indexes to speed up schedule and season lookups
CREATE INDEX IF NOT EXISTS idx_ratings_year ON team_power_ratings(year);
CREATE INDEX IF NOT EXISTS idx_games_year_teams ON games(year, home_team, away_team);