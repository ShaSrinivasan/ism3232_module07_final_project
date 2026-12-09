import json
import math

import database


def _norm_cdf(z):
    """Standard Normal cumulative distribution function using built-in math.erf."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


class GridironTools:
    def __init__(self, db_file):
        self.db_file = db_file

    def tool_list(self):
        """Return the list of available tool functions."""
        return [
            self.look_up_team_rating,
            self.simulate_realignment,
            self.look_up_schedule,
            self.request_rating_override,
            self.check_request,
        ]

    # --- THREE HELPERS COPIED AS-IS ---
    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,#'s around each word."""
        cleaned = []
        for word in text.lower().split():
            word = word.strip("?.!,#\"'“”‘’")
            word = word.removesuffix("'s").removesuffix("’s")
            cleaned.append(word)
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False

    # --- INTERNAL MATCHING HELPERS ---
    def _all_known_team_seasons(self):
        """Return all known team_season strings from both ratings and games, longest first."""
        candidates = set(database.team_season_names(self.db_file))
        for g in database.query_all(
            self.db_file, "SELECT DISTINCT year, home_team, away_team FROM games"
        ):
            candidates.add(f"{g['year']} {g['home_team']}")
            candidates.add(f"{g['year']} {g['away_team']}")
        return sorted(candidates, key=len, reverse=True)

    def _extract_team_season(self, text):
        """Find a known team_season (e.g. '2003 Florida State') inside a whole sentence."""
        haystack = self.words(text)
        for candidate in self._all_known_team_seasons():
            if self.words(candidate) in haystack:
                return candidate
        return text.strip()

    def _extract_all_team_seasons(self, text):
        """Return all known team_season strings found in text, ordered by appearance."""
        haystack = self.words(text)
        matches = []
        for candidate in self._all_known_team_seasons():
            token = self.words(candidate)
            idx = haystack.find(token)
            if idx != -1:
                matches.append((idx, candidate))

        matches.sort(key=lambda pair: pair[0])
        return [m[1] for m in matches]

    def _extract_int(self, text):
        """Extract the first integer token from a sentence or string."""
        for token in self.words(text).split():
            if token.isdigit():
                return int(token)
        return None

    # --- LOOKUP TOOLS ---
    def look_up_team_rating(self, team_season):
        """Look up a college football team's era-adjusted composite power rating and Z-scores.

        Args:
            team_season: The team and year (e.g. '2003 Florida State') or sentence mentioning it.
        """
        matched = self._extract_team_season(team_season)
        row = database.find_team_rating(self.db_file, matched)
        if not row:
            return f"No rating found for '{team_season}'."
        return (
            f"{row['team_season']} ({row['conference']}): "
            f"Power Rating {row['power_rating']:+.2f} | "
            f"SP+ Overall {row['sp_overall']} | "
            f"Z-Scores -> Off: {row['z_off']}, Def: {row['z_def']}, MOV: {row['z_mov']}."
        )

    def look_up_schedule(self, team_season):
        """Look up a team's regular-season schedule and opponents for a given year.

        Args:
            team_season: The team and year (e.g. '2024 Alabama') or sentence mentioning it.
        """
        matched = self._extract_team_season(team_season)
        parts = matched.split(" ", 1)
        if len(parts) < 2 or not parts[0].isdigit():
            return f"Could not determine year and team from '{team_season}'."
        year, team = int(parts[0]), parts[1]
        games = database.get_team_schedule(self.db_file, year, team)
        if not games:
            return f"No games found for {year} {team}."
        lines = []
        for g in games:
            if g["home_team"] == team:
                loc = "Neutral vs" if g["neutral_site"] else "vs"
                opp = g["away_team"]
            else:
                loc = "Neutral vs" if g["neutral_site"] else "@"
                opp = g["home_team"]
            lines.append(f"Wk {g['week']}: {loc} {opp}")
        return f"{year} {team} schedule ({len(games)} games): " + ", ".join(lines) + "."

    def simulate_realignment(self, team_season, target_schedule):
        """Simulate a transplanted team playing another team's schedule across 10,000 seasons.

        Args:
            team_season: The historical team to transplant (e.g. '1980 Notre Dame').
            target_schedule: The target team-season schedule to play (e.g. '2001 Miami').
        """
        if team_season.strip() == target_schedule.strip():
            found = self._extract_all_team_seasons(team_season)
            src_matched = found[0] if len(found) >= 1 else team_season.strip()
            tgt_matched = found[1] if len(found) >= 2 else ""
        else:
            src_matched = self._extract_team_season(team_season)
            tgt_matched = self._extract_team_season(target_schedule)

        # If Ollama swapped the arguments (e.g. put the schedule team first), detect and swap back
        tgt_parts = tgt_matched.split(" ", 1)
        src_parts = src_matched.split(" ", 1)
        if (
            len(tgt_parts) == 2
            and tgt_parts[0].isdigit()
            and not database.get_team_schedule(
                self.db_file, int(tgt_parts[0]), tgt_parts[1]
            )
            and len(src_parts) == 2
            and src_parts[0].isdigit()
            and database.get_team_schedule(
                self.db_file, int(src_parts[0]), src_parts[1]
            )
        ):
            src_matched, tgt_matched = tgt_matched, src_matched

        src_row = database.find_team_rating(self.db_file, src_matched)
        if not src_row:
            return f"No rating found for transplanted team '{team_season}'."

        parts = tgt_matched.split(" ", 1)
        if len(parts) < 2 or not parts[0].isdigit():
            return f"Could not determine target year and team from '{target_schedule}'."
        target_year, replaced_team = int(parts[0]), parts[1]

        games = database.get_team_schedule(self.db_file, target_year, replaced_team)
        if not games:
            return f"No schedule found for {target_year} {replaced_team}."

        ratings_lookup = {
            r["team"]: r["power_rating"]
            for r in database.all_team_ratings(self.db_file)
            if r["year"] == target_year
        }

        expected_wins = 0.0
        for g in games:
            is_home = g["home_team"] == replaced_team
            opp = g["away_team"] if is_home else g["home_team"]
            opp_rating = ratings_lookup.get(opp, -22.0)
            hfa = 0.0 if g["neutral_site"] else (2.5 if is_home else -2.5)
            spread = (src_row["power_rating"] - opp_rating) + hfa
            expected_wins += _norm_cdf(spread / 13.5)

        avg_losses = len(games) - expected_wins
        opp_list = ", ".join(
            f"Wk {g['week']} ({'vs' if g['home_team'] == replaced_team else '@'} "
            f"{g['away_team'] if g['home_team'] == replaced_team else g['home_team']})"
            for g in games
        )
        return (
            f"10,000-season simulation of {src_row['team_season']} playing "
            f"{target_year} {replaced_team}'s {len(games)}-game schedule [{opp_list}]: "
            f"Projected average record {expected_wins:.1f} W - {avg_losses:.1f} L. "
            f"(Note: Model simulates win probabilities only, not individual game scores.)"
        )

    # --- CHANGE TOOL & CHECK REQUEST ---
    def request_rating_override(
        self, team_season, new_rating, requester_name="Analyst"
    ):
        """File a change request to update a team's composite power rating for staff approval.

        Args:
            team_season: The team and year to update (e.g. '2003 Florida State').
            new_rating: The proposed new numeric power rating.
            requester_name: Name of the person requesting the change.
        """
        matched = self._extract_team_season(team_season)
        row = database.find_team_rating(self.db_file, matched)
        if not row:
            return f"Cannot file request: '{team_season}' not found."

        rating_val = None
        for token in str(new_rating).replace(",", " ").split():
            try:
                val = float(token)
                if not (1900 <= val <= 2099 and "." not in token):
                    rating_val = val
                    break
            except ValueError:
                continue
        if rating_val is None:
            return f"Invalid power rating value: '{new_rating}'."

        payload = json.dumps({"power_rating": rating_val})
        req_id = database.add_change_request(
            self.db_file,
            requester_name or "Analyst",
            "RATING_OVERRIDE",
            row["team_season"],
            payload,
        )
        return (
            f"Request {req_id} filed and is PENDING staff approval to set "
            f"{row['team_season']} power rating to {rating_val:+.2f}."
        )

    def check_request(self, request_id):
        """Check the current approval status of a filed change request.

        Args:
            request_id: The numeric ID of the change request (e.g. '1' or '#2').
        """
        req_num = self._extract_int(str(request_id))
        if req_num is None:
            return f"Could not find a request number in '{request_id}'."
        req = database.find_request(self.db_file, req_num)
        if not req:
            return f"Request {req_num} not found."
        return (
            f"Request {req['request_id']} ({req['request_type']} for "
            f"{req['target_team_season']}): status is {req['status']}."
        )

    # --- RUN DOOR ---
    def run(self, name, arguments, history):
        """Dispatch a tool call by name with cleaned arguments and conversation history check."""
        if name == "look_up_team_rating":
            raw = self.clean(arguments, "team_season")
            if not raw:
                return "Please provide a team and year to look up."
            matched = self._extract_team_season(raw)
            if not self.customer_said(history, matched):
                return f"The customer has not given '{matched}' in the conversation."
            return self.look_up_team_rating(matched)

        if name == "look_up_schedule":
            raw = self.clean(arguments, "team_season")
            if not raw:
                return "Please provide a team and year for the schedule."
            matched = self._extract_team_season(raw)
            if not self.customer_said(history, matched):
                return f"The customer has not given '{matched}' in the conversation."
            return self.look_up_schedule(matched)

        if name == "simulate_realignment":
            src = self.clean(arguments, "team_season")
            tgt = self.clean(arguments, "target_schedule")
            if not src or not tgt:
                return "Please provide both a transplanted team and a target schedule."
            if src == tgt:
                found = self._extract_all_team_seasons(src)
                if len(found) < 2:
                    return (
                        "Please provide both a transplanted team and a target schedule."
                    )
                src_matched, tgt_matched = found[0], found[1]
            else:
                src_matched = self._extract_team_season(src)
                tgt_matched = self._extract_team_season(tgt)
            if not self.customer_said(history, src_matched) or not self.customer_said(
                history, tgt_matched
            ):
                return "The customer has not given those teams in the conversation."
            return self.simulate_realignment(src_matched, tgt_matched)

        if name == "request_rating_override":
            raw_team = self.clean(arguments, "team_season")
            raw_rating = self.clean(arguments, "new_rating")
            requester = self.clean(arguments, "requester_name") or "Analyst"
            if not raw_team or not raw_rating:
                return "Please provide both a team and a new power rating."
            matched = self._extract_team_season(raw_team)
            if not self.customer_said(history, matched):
                return f"The customer has not given '{matched}' in the conversation."

            rating_token = None
            for token in str(raw_rating).replace(",", " ").split():
                try:
                    val = float(token)
                    if not (1900 <= val <= 2099 and "." not in token):
                        rating_token = token.strip("?.!,#")
                        break
                except ValueError:
                    continue

            if not rating_token or not self.customer_said(history, rating_token):
                return (
                    "The customer has not given that power rating in the conversation."
                )

            return self.request_rating_override(matched, rating_token, requester)

        if name == "check_request":
            raw_id = self.clean(arguments, "request_id")
            if not raw_id:
                return "Please provide a request ID to check."
            req_num = self._extract_int(raw_id)
            if req_num is None:
                return f"Could not find a request number in '{raw_id}'."
            if not self.customer_said(history, str(req_num)):
                return (
                    f"The customer has not given request {req_num} in the conversation."
                )
            return self.check_request(str(req_num))

        return f"Unknown tool: {name}"
