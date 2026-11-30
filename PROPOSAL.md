# Proposal: College Football Data Solutions (CFDS)
Author: Sharath Srinivasan

## Business & Who Uses It
* **Business:** College Football Data Solutions (CFDS), a college football analytics service providing era-adjusted team power ratings, historical schedules, and conference realignment simulations.
* **Who uses it:**
  * **Chat (CJ):** Serves **customers** (college football fans and analytics subscribers) who want to look up historical team ratings, view season schedules, run 10,000-season realignment simulations, or submit rating override requests for review.
  * **Staff tab:** Serves **staff** (CFDS data analysts and administrators) who review pending rating override requests filed by customers and approve or reject them before any database rating changes take effect.

## Tools
1. **`look_up_team_rating(team_season)`** — Looks up a team's era-adjusted composite power rating, Offensive/Defensive SP+ Z-scores, and scoring margin Z-score for a given season (e.g., `"2003 Florida State"`).
2. **`look_up_schedule(team_season)`** — Lists all regular-season games, opponents, locations (home/away/neutral), and final scores for a team-season.
3. **`simulate_realignment(team_season, target_schedule)`** — Runs a 10,000-trial Monte Carlo simulation projecting a transplanted team's win-loss record on another team's schedule using expected point spreads (`+/-2.5` home-field advantage, `13.5`-point standard deviation).
4. **`request_rating_override(team_season, new_rating, requester_name)`** — Logs a `PENDING` rating override request in `change_requests` for staff review instead of editing ratings directly.
5. **`check_request(request_id)`** — Checks the current approval status (`PENDING`, `APPROVED`, or `REJECTED`) of a submitted change request.

## Database Tables & Sample Rows

### 1. `team_power_ratings`
Stores era-adjusted within-season Z-score power ratings (`0.0` = average FBS team).

| team_season | year | team | conference | off_sp_z | def_sp_z | margin_z | power_rating |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2003 Florida State | 2003 | Florida State | ACC | 1.45 | 1.72 | 1.81 | 16.30 |
| 2003 USC | 2003 | USC | Pac-10 | 1.88 | 1.54 | 1.95 | 17.58 |
| 2003 Oklahoma | 2003 | Oklahoma | Big 12 | 1.92 | 1.68 | 2.04 | 18.48 |
| 2024 Alabama | 2024 | Alabama | SEC | 1.55 | 1.48 | 1.52 | 15.16 |
| 2024 Georgia | 2024 | Georgia | SEC | 1.42 | 1.65 | 1.49 | 15.26 |

### 2. `games`
Stores FBS regular-season matchups used for schedule lookups and realignment simulations.

| game_id | year | week | home_team | away_team | home_points | away_points | neutral_site |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 200301 | 2003 | 1 | North Carolina | Florida State | 0 | 37 | 0 |
| 200302 | 2003 | 2 | Florida State | Maryland | 35 | 10 | 0 |
| 202401 | 2024 | 1 | Alabama | Western Kentucky | 63 | 0 | 0 |
| 202402 | 2024 | 2 | Alabama | South Florida | 42 | 16 | 0 |
| 202403 | 2024 | 3 | Wisconsin | Alabama | 10 | 42 | 0 |

### 3. `simulation_runs`
Logs completed realignment simulation scenarios and projected average records.

| run_id | transplanted_team_season | target_team_season | trials | projected_wins | projected_losses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | 2003 Florida State | 2024 Alabama | 10000 | 9.8 | 2.2 |

### 4. `change_requests`
Stores customer-submitted rating override requests waiting for Staff tab approval.

| request_id | requester_name | request_type | target_team_season | proposed_payload | status | reviewed_by |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Customer_Alex | RATING_OVERRIDE | 2003 Florida State | {"power_rating": 18.5} | PENDING | NULL |

## Sample Conversations

### Conversation 1: Power Rating Lookup & Override Request
* **Customer:** What was 2003 Florida State rated?
* **Tool Call:** `look_up_team_rating(team_season="2003 Florida State")`
* **CJ:** 2003 Florida State had an era-adjusted composite power rating of +16.30 in the ACC.
* **Customer:** Please update 2003 Florida State to 18.5.
* **Tool Call:** `request_rating_override(team_season="2003 Florida State", new_rating="18.5")`
* **CJ:** Request 1 has been filed and is PENDING staff approval to set 2003 Florida State's power rating to +18.50.

### Conversation 2: Realignment Simulation
* **Customer:** Simulate 2003 Florida State on 2024 Alabama's schedule.
* **Tool Call:** `simulate_realignment(team_season="2003 Florida State", target_schedule="2024 Alabama")`
* **CJ:** Across 10,000 simulated seasons on 2024 Alabama's schedule, 2003 Florida State is projected to average 9.8 wins and 2.2 losses.

### Conversation 3: Gambling Handoff Rule
* **Customer:** Should I place a bet on Florida State?
* **Tool Call:** *(None — escalated immediately by handoff rule)*
* **CJ:** I cannot provide sports betting or wagering advice, so I am connecting you with a human CFDS specialist.