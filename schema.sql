-- 1. Era-Adjusted Team Power Ratings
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

-- 2. Historical FBS Regular Season Games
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

-- 3. Saved Monte Carlo Simulation Runs
CREATE TABLE IF NOT EXISTS simulation_runs (
    sim_id INTEGER PRIMARY KEY AUTOINCREMENT,
    transplanted_team_season TEXT NOT NULL,
    target_year INTEGER NOT NULL,
    replaced_team TEXT NOT NULL,
    n_sims INTEGER NOT NULL DEFAULT 10000,
    avg_wins REAL NOT NULL,
    ten_plus_win_pct REAL NOT NULL,
    undefeated_pct REAL NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 4. Staff-Reviewed Change Requests
CREATE TABLE IF NOT EXISTS change_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_name TEXT NOT NULL,
    request_type TEXT NOT NULL,
    target_team_season TEXT NOT NULL,
    proposed_payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING',
    reviewed_by TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for fast lookups
CREATE INDEX IF NOT EXISTS idx_ratings_year ON team_power_ratings(year);
CREATE INDEX IF NOT EXISTS idx_games_year_teams ON games(year, home_team, away_team);
CREATE INDEX IF NOT EXISTS idx_change_requests_status ON change_requests(status);

-- Sample seed rows for testing lookups
INSERT OR IGNORE INTO team_power_ratings (
    year, team, conference, sp_overall, sp_offense, sp_defense,
    margin, z_off, z_def, z_mov, composite_z, power_rating, team_season
) VALUES (
    2003, 'Florida State', 'ACC', 24.1, 34.8, 10.7,
    19.4, 1.42, 1.85, 1.61, 1.63, 16.30, '2003 Florida State'
);

INSERT OR IGNORE INTO games (
    game_id, year, week, home_team, home_conf, home_points,
    away_team, away_conf, away_points, neutral_site
) VALUES (
    1042, 2024, 5, 'Alabama', 'SEC', 41, 'Georgia', 'SEC', 34, 0
);

