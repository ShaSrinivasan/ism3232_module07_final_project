# app.py
# Author: Sharath Srinivasan

import json
import math
import shutil
import sqlite3
import tempfile

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from agent import SupportChatbot
from database import (
    all_team_ratings,
    approve_request,
    create_tables,
    ratings_by_conference,
    reject_request,
    set_team_rating,
    team_season_names,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import GridironTools

st.set_page_config(page_title="College Football Data Solutions (CFDS)", layout="wide")

if "session_db" not in st.session_state:
    with tempfile.NamedTemporaryFile(
        prefix="session_", suffix=".db", delete=False
    ) as tmp:
        session_path = tmp.name
    shutil.copyfile(DB_FILE, session_path)
    st.session_state.session_db = session_path

active_db = st.session_state.session_db

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model the sidebar asks for."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Write text in the page. A $ is escaped so Streamlit does not read it as math."""
    st.markdown(text.replace("$", "\\$"))


def build_swapped_schedule_df(db_path, target_year, replaced_team, transplant_rating):
    """Build a game-by-game schedule DataFrame with win probabilities from cfds.db."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        games = conn.execute(
            """
            SELECT week, home_team, home_conf, away_team, away_conf, neutral_site
            FROM games
            WHERE year = ? AND (home_team = ? OR away_team = ?)
            ORDER BY week ASC, game_id ASC
            """,
            (target_year, replaced_team, replaced_team),
        ).fetchall()

        ratings_rows = conn.execute(
            "SELECT team, conference, power_rating FROM team_power_ratings WHERE year = ?",
            (target_year,),
        ).fetchall()

    rating_lookup = {
        r["team"]: (r["power_rating"], r["conference"] or "Independent")
        for r in ratings_rows
    }

    records = []
    for g in games:
        is_home = g["home_team"] == replaced_team
        opponent = g["away_team"] if is_home else g["home_team"]
        opp_rating, opp_conf = rating_lookup.get(opponent, (10.0, "Independent"))

        if g["neutral_site"]:
            location = "Neutral"
            hfa = 0.0
        elif is_home:
            location = "Home"
            hfa = 2.5
        else:
            location = "Away"
            hfa = -2.5

        expected_margin = (transplant_rating - opp_rating) + hfa
        win_prob = 1.0 / (1.0 + math.exp(-expected_margin / 7.5))

        records.append(
            {
                "Week": g["week"],
                "Location": location,
                "Opponent": opponent,
                "Conference": opp_conf,
                "Opp Power Rating": round(opp_rating, 2),
                "Projected Spread": f"{-expected_margin:+.1f}",
                "Win Probability": f"{win_prob * 100:.1f}%",
                "_raw_prob": win_prob,
            }
        )

    return pd.DataFrame(records)


def run_monte_carlo(schedule_df, n_sims=10000, seed=42):
    """Simulate n_sims seasons from the game-by-game _raw_prob column."""
    if schedule_df.empty:
        return np.zeros(n_sims, dtype=int)
    rng = np.random.default_rng(seed)
    probs = schedule_df["_raw_prob"].to_numpy()
    draws = rng.random((n_sims, len(probs))) < probs
    return draws.sum(axis=1)


create_tables(active_db)
st.title("College Football Data Solutions (CFDS)")

choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look up team ratings and schedules but cannot run simulations or file a rating override."
)

if "bot" not in st.session_state:
    tools = GridironTools(active_db)
    st.session_state.bot = SupportChatbot("CJ", INSTRUCTIONS, tools, KeywordModel())
bot = st.session_state.bot
bot.model = make_model(choice)

if st.sidebar.button("Reset Demo Session"):
    shutil.copyfile(DB_FILE, active_db)
    bot.history.clear()
    st.session_state.notice = "Session database reset to clean 1970–2025 master data."
    st.rerun()

chat_tab, explore_tab, staff_tab = st.tabs(["Chat", "Explore", "Staff"])

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])
    user_message = st.chat_input(
        "Ask CJ about a team rating, schedule, realignment simulation, or a rating override"
    )
    if user_message:
        with st.spinner("CJ is thinking..."):
            bot.respond(user_message)
        st.rerun()

with explore_tab:
    st.subheader("College Football Era-Adjusted Realignment Simulator")
    st.markdown(
        "Drop any historical CFB team into another era's schedule and simulate **10,000 seasons**."
    )

    all_rows = all_team_ratings(active_db)
    ratings_df = pd.DataFrame(all_rows)

    if not ratings_df.empty:
        c_left, c_mid, c_right = st.columns([2, 1, 2])
        team_options = sorted(ratings_df["team_season"].unique(), reverse=True)
        default_idx = (
            team_options.index("2003 Florida State")
            if "2003 Florida State" in team_options
            else 0
        )
        selected_team_season = c_left.selectbox(
            "1. Transplanted Team", team_options, index=default_idx
        )

        years = sorted(ratings_df["year"].unique(), reverse=True)
        target_year = c_mid.selectbox("2. Target Season", years)

        year_teams = sorted(
            ratings_df[ratings_df["year"] == target_year]["team"].unique()
        )
        replaced_team = c_right.selectbox("3. Replace Team's Schedule", year_teams)

        transplant_rating = float(
            ratings_df[ratings_df["team_season"] == selected_team_season].iloc[0][
                "power_rating"
            ]
        )

        schedule_df = build_swapped_schedule_df(
            active_db, int(target_year), replaced_team, transplant_rating
        )

        if schedule_df.empty:
            st.warning(
                f"No regular-season games found in cfds.db for {target_year} {replaced_team}."
            )
        else:
            sim_wins = run_monte_carlo(schedule_df, n_sims=10000)

            # --- KPI METRICS ---
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Era-Adjusted Power Rating", f"{transplant_rating:+.1f}")
            col2.metric(
                "Projected Avg Record",
                f"{sim_wins.mean():.1f} - {len(schedule_df) - sim_wins.mean():.1f}",
            )
            col3.metric(
                "10+ Win Season Odds", f"{(np.mean(sim_wins >= 10) * 100):.1f}%"
            )
            col4.metric(
                "Undefeated Odds",
                f"{(np.mean(sim_wins == len(schedule_df)) * 100):.1f}%",
            )

            # --- WIN DISTRIBUTION CHART ---
            st.subheader(
                f"10,000-Season Win Distribution ({selected_team_season} playing "
                f"{target_year} {replaced_team}'s schedule)"
            )
            win_counts = pd.Series(sim_wins).value_counts().sort_index().reset_index()
            win_counts.columns = ["Wins", "Simulations"]
            win_counts["Probability (%)"] = (win_counts["Simulations"] / 10000) * 100

            fig = px.bar(
                win_counts,
                x="Wins",
                y="Probability (%)",
                text=win_counts["Probability (%)"].round(1).astype(str) + "%",
            )
            fig.update_layout(xaxis={"dtick": 1})
            st.plotly_chart(fig, width="stretch")

            # --- GAME-BY-GAME TABLE ---
            st.subheader("Game-by-Game Win Probabilities")
            st.dataframe(
                schedule_df.drop(columns=["_raw_prob"]),
                width="stretch",
                hide_index=True,
            )

    st.divider()
    st.subheader("Browse All Team Power Ratings (1970–2025)")
    if not ratings_df.empty:
        f_year, f_conf, f_search = st.columns([1, 1, 2])
        sel_year = f_year.selectbox(
            "Filter Season",
            ["All"] + sorted(ratings_df["year"].unique(), reverse=True),
            key="browse_year",
        )
        confs = ["All"] + sorted(
            [c for c in ratings_df["conference"].dropna().unique() if c]
        )
        sel_conf = f_conf.selectbox("Filter Conference", confs, key="browse_conf")
        query = f_search.text_input(
            "Search Team", placeholder="e.g. Nebraska, Miami, Alabama"
        )

        filtered_df = ratings_df.copy()
        if sel_year != "All":
            filtered_df = filtered_df[filtered_df["year"] == sel_year]
        if sel_conf != "All":
            filtered_df = filtered_df[filtered_df["conference"] == sel_conf]
        if query:
            filtered_df = filtered_df[
                filtered_df["team_season"].str.contains(query, case=False, na=False)
            ]
        st.dataframe(filtered_df, width="stretch", hide_index=True)

with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    st.subheader("Conference Ratings Report")
    st.dataframe(ratings_by_conference(active_db), width="stretch", hide_index=True)

    st.subheader("Edit Team Power Rating")
    names = team_season_names(active_db)
    if names:
        with st.form("edit_rating_form"):
            selected_team = st.selectbox("Team-Season", names)
            new_rating = st.number_input(
                "New Power Rating",
                min_value=-50.0,
                max_value=50.0,
                value=15.0,
                step=0.01,
            )
            if st.form_submit_button("Save Rating"):
                set_team_rating(active_db, selected_team, new_rating)
                st.session_state.notice = (
                    f"Updated {selected_team} to {new_rating:+.2f}."
                )
                st.rerun()

    st.subheader("Pending Rating Override Requests")
    pending = waiting_requests(active_db)
    if not pending:
        st.write("Nothing is waiting.")
    else:
        for request in pending:
            req_id = request["request_id"]
            target_team = request["target_team_season"]
            try:
                payload_obj = json.loads(request["proposed_payload"])
                proposed_val = payload_obj.get(
                    "power_rating", request["proposed_payload"]
                )
            except (TypeError, json.JSONDecodeError):
                proposed_val = request["proposed_payload"]

            text_col, approve_col, reject_col = st.columns([4, 1, 1])
            text_col.write(
                f"Request #{req_id}: **{target_team}** -> `{proposed_val}` "
                f"(by {request['requester_name']})"
            )
            if approve_col.button("Approve", key=f"approve_{req_id}"):
                st.session_state.notice = approve_request(active_db, req_id)
                st.rerun()
            if reject_col.button("Reject", key=f"reject_{req_id}"):
                st.session_state.notice = reject_request(active_db, req_id)
                st.rerun()

    st.subheader("All Team Power Ratings")
    st.dataframe(all_team_ratings(active_db), width="stretch", hide_index=True)
