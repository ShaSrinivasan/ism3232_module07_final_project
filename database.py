import json
import sqlite3
from pathlib import Path


# --- 1. CORE HELPERS (Copy-as-is pattern) ---
def _connect(db_file):
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    return conn


def query_all(db_file, sql, params=()):
    with _connect(db_file) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def query_one(db_file, sql, params=()):
    with _connect(db_file) as conn:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None


def change(db_file, sql, params=()):
    with _connect(db_file) as conn:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid


def create_tables(db_file, schema_file="schema.sql"):
    schema_path = Path(schema_file)
    if not schema_path.exists():
        # Fallback if schema.sql sits right next to database.py
        schema_path = Path(__file__).parent / schema_file
    sql_script = schema_path.read_text(encoding="utf-8")
    with _connect(db_file) as conn:
        conn.executescript(sql_script)
        conn.commit()


def reset_database(db_file):
    """Delete all four tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS simulation_runs")
    conn.execute("DROP TABLE IF EXISTS games")
    conn.execute("DROP TABLE IF EXISTS team_power_ratings")
    conn.commit()
    conn.close()
    create_tables(db_file)


# --- 2. BUSINESS LOOKUPS (Matches find_order & product_names) ---
def find_team_rating(db_file, team_season):
    """Lookup a single team-season rating row by its unique team_season label."""
    sql = "SELECT * FROM team_power_ratings WHERE team_season = ?"
    return query_one(db_file, sql, (team_season,))


def find_game(db_file, game_id):
    """Lookup a single game row by game_id."""
    sql = "SELECT * FROM games WHERE game_id = ?"
    return query_one(db_file, sql, (game_id,))


def team_season_names(db_file):
    """Return all team_season strings so tools and dropdowns can list available teams."""
    sql = "SELECT team_season FROM team_power_ratings ORDER BY year DESC, team ASC"
    rows = query_all(db_file, sql)
    return [row["team_season"] for row in rows]


def get_team_schedule(db_file, year, team):
    """Fetch all regular-season games for a given team in a target year."""
    sql = """
        SELECT * FROM games
        WHERE year = ? AND (home_team = ? OR away_team = ?)
        ORDER BY week ASC
    """
    return query_all(db_file, sql, (year, team, team))


def all_team_ratings(db_file):
    """List all team ratings for main.py."""
    sql = "SELECT * FROM team_power_ratings ORDER BY power_rating DESC"
    return query_all(db_file, sql)


def log_simulation_run(
    db_file,
    transplanted_team_season,
    target_year,
    replaced_team,
    n_sims,
    avg_wins,
    ten_plus_win_pct,
    undefeated_pct,
):
    """Optional helper to save a simulation summary to simulation_runs."""
    sql = """
        INSERT INTO simulation_runs (
            transplanted_team_season, target_year, replaced_team,
            n_sims, avg_wins, ten_plus_win_pct, undefeated_pct
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    return change(
        db_file,
        sql,
        (
            transplanted_team_season,
            target_year,
            replaced_team,
            n_sims,
            avg_wins,
            ten_plus_win_pct,
            undefeated_pct,
        ),
    )


# --- 3. CHANGE REQUESTS & STAFF REVIEW ---
def ratings_by_conference(db_file):
    """Return team counts and average power ratings grouped by conference."""
    sql = (
        "SELECT conference, COUNT(*) AS teams, "
        "ROUND(AVG(power_rating), 2) AS avg_rating "
        "FROM team_power_ratings "
        "GROUP BY conference "
        "ORDER BY avg_rating DESC"
    )
    return query_all(db_file, sql)


def set_team_rating(db_file, team_season, power_rating):
    """Set the power_rating for one team_season in team_power_ratings."""
    change(
        db_file,
        "UPDATE team_power_ratings SET power_rating = ? WHERE team_season = ?",
        (float(power_rating), team_season),
    )


def add_change_request(
    db_file, requester_name, request_type, target_team_season, proposed_payload
):
    """Files a new PENDING change request from chat."""
    if not isinstance(proposed_payload, str):
        proposed_payload = json.dumps(proposed_payload)
    sql = """
        INSERT INTO change_requests (
            requester_name, request_type, target_team_season, proposed_payload, status
        )
        VALUES (?, ?, ?, ?, 'PENDING')
    """
    return change(
        db_file,
        sql,
        (requester_name, request_type, target_team_season, proposed_payload),
    )


def find_request(db_file, request_id):
    """Lookup a single change request by request_id."""
    sql = "SELECT * FROM change_requests WHERE request_id = ?"
    return query_one(db_file, sql, (request_id,))


def waiting_requests(db_file):
    """Return all PENDING change requests for the Staff tab."""
    sql = (
        "SELECT * FROM change_requests WHERE status = 'PENDING' ORDER BY request_id ASC"
    )
    return query_all(db_file, sql)


def approve_request(db_file, request_id, reviewed_by="Staff"):
    """Applies the approved change to the target table, then marks the request APPROVED."""
    req = find_request(db_file, request_id)
    if not req:
        return f"Request {request_id} not found."
    if req["status"] == "APPROVED":
        return f"Request {request_id} is already approved."
    if req["status"] == "REJECTED":
        return f"Request {request_id} was already rejected."

    payload = json.loads(req["proposed_payload"])

    if req["request_type"] == "RATING_OVERRIDE":
        new_rating = float(payload["power_rating"])
        change(
            db_file,
            "UPDATE team_power_ratings SET power_rating = ? WHERE team_season = ?",
            (new_rating, req["target_team_season"]),
        )
    elif req["request_type"] == "CUSTOM_GAME":
        change(
            db_file,
            """
            INSERT INTO games (year, week, home_team, home_conf, away_team, away_conf, neutral_site)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(payload["year"]),
                int(payload["week"]),
                payload["home_team"],
                payload.get("home_conf", ""),
                payload["away_team"],
                payload.get("away_conf", ""),
                int(payload.get("neutral_site", 0)),
            ),
        )

    change(
        db_file,
        "UPDATE change_requests SET status = 'APPROVED', reviewed_by = ? WHERE request_id = ?",
        (reviewed_by, request_id),
    )
    return f"Request {request_id} approved."


def reject_request(db_file, request_id, reviewed_by="Staff"):
    """Marks a pending change request as REJECTED."""
    req = find_request(db_file, request_id)
    if not req:
        return f"Request {request_id} not found."
    if req["status"] == "REJECTED":
        return f"Request {request_id} is already rejected."
    if req["status"] == "APPROVED":
        return f"Request {request_id} is already approved."

    change(
        db_file,
        "UPDATE change_requests SET status = 'REJECTED', reviewed_by = ? WHERE request_id = ?",
        (reviewed_by, request_id),
    )
    return f"Request {request_id} rejected."
