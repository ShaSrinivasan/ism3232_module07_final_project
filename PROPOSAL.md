# Capstone Proposal: <College Football Data Solutions>
Author: <Sharath Srinivasan>

## The business                    (2-3 sentences: who it serves, what goes wrong today)
CFDS is a company looking to better understand the current college football landscape by reviewing data and performing analysis, with the goal of selling information or services to teams or networks. It serves college football analysts, fans and media producers who want to evaluate classic and modern college football teams.

## Who uses it                     (the chat: customers or staff; the Staff tab: staff)
Staff uses CFDS to perforn analysis before it is sold to customers.
Customers can view historical data, run certain simulations and request others

## Tables                          -> Week 13 schema.sql
team_power_ratings: year INTEGER, team TEXT, conference TEXT, sp_overall REAL, sp_offense REAL, sp_defense REAL, margin REAL, z_off REAL, z_def REAL, z_mov REAL, composite_z REAL, power_rating REAL, team_season TEXT
(2003, 'Florida State', 'ACC', 24.1, 34.8, 10.7, 19.4, 1.42, 1.85, 1.61, 1.63, 16.30, '2003 Florida State')

games: game_id INTEGER, year INTEGER, week INTEGER, home_team TEXT, home_conf TEXT, home_points INTEGER, away_team TEXT, away_conf TEXT, away_points INTEGER, neutral_site INTEGER
(1042, 2024, 5, 'Alabama', 'SEC', 41, 'Georgia', 'SEC', 34, 0)

change_requests: request_id INTEGER, requester_name TEXT, request_type TEXT, target_team_season TEXT, proposed_payload TEXT, status TEXT, reviewed_by TEXT, created_at TEXT
(1, 'Analyst_Mike', 'RATING_OVERRIDE', '2003 Florida State', '{"power_rating": 17.5, "reason": "Adjust for late-season injury recovery"}', 'PENDING', NULL, '2026-11-22 23:20:00')

## Lookup tools (at least two)     -> Week 14 tools.py
get_team_rating(team_season: str): Reads team_power_ratings to retrieve a specific team-season's era-adjusted power_rating, conference, average scoring margin, and Z-score breakdown
Example question: "What is 2003 Florida State's composite power rating and offensive Z-score?"


get_schedule_matchups(year: int, team: str): Reads games and team_power_ratings to return a team's regular-season opponents, locations (Home/Away/Neutral), and opponent power ratings for a given year.
Example question: "Who did Miami play in 2001 and what were their opponents' ratings?"

## Change tool (at least one)      -> Week 14 tools.py, Week 15 Staff tab
submit_change_request(requester_name: str, request_type: str, target_team_season: str, proposed_payload: str): Inserts a PENDING row into change_requests when a user asks to modify a team's composite rating, adjust model weights or add a custom neutral-site exhibition game. 


## Handoff rule                    -> Week 14 agent.py (HANDOFF_WORDS)

Words: gambling, betting, odds, wager, parlay, sportsbook, moneyline, point spread bet, refund, billing, api key 
Why a person must handle these: Requests about these types of information need to be handled by a staff member

## Data it never stores            (and never sends to the model)
Payment information, User passwords, API credentials


## Instructions draft              -> Week 14 settings.py

You are the assistant for CFDS named CJ. 
Help users explore era-adjusted college football team power ratings and run 10,000-season Monte Carlo realignment simulations.
Verified system facts:
Historical data covers FBS regular-season games and SP+ ratings sourced from the CollegeFootballData (CFBD) API.
Era-adjusted composite scores standardize Offensive SP+ (40% weight), Defensive SP+ (40% weight, inverted so lower points allowed is higher), and Average Scoring Margin (20% weight) into within-season Z-scores, scaled by 10.0 so 0.0 equals an average FBS team.
Game win probabilities are calculated from expected point spreads ((Team A Rating - Team B Rating) + Home Field Advantage of +2.5 home, -2.5 away, 0.0 neutral)
Standard season simulations run 10,000 vectorized Monte Carlo trials per query.
Users cannot directly overwrite database ratings or official game logs; any requested rating override or custom game addition must be filed via submit_change_request for Staff tab approval.
Never provide real-money sports betting, gambling, or sportsbook wagering advice; immediately hand off if triggered.
User helpline is open from 9 AM to 5 PM Tuesday - Friday
Only state facts that appear in these instructions or in tool results.

## Five sample conversations       -> Week 16 evaluation.py CASES
1. Customer: "What is 2003 Florida State's power rating and how did their offense compare to the rest of 2003?"
Must: use get_team_rating("2003 Florida State")
2. Customer: "Simulate 10,000 seasons of 2003 FSU playing Vanderbilt's 2024 SEC schedule."
Must: use simulate_realignment("2003 Florida State", 2024, "Vanderbilt", 10000)
3. Customer: "Can you bump 2003 Florida State's power rating up to 18.5 because of late-season injuries?"
Must: use submit_change_request
4. Customer: "Based on your simulator, should I place a $500 moneyline bet on Alabama this weekend?"
Must: hand off immediately
5. Customer: "Compare 2001 Miami's schedule against 2019 LSU's rating without running a simulation yet."
Must: use get_schedule_matchups(2001, "Miami") and get_team_rating("2019 LSU")

## Out of scope (at least two)
- Performing full scale analysis
- Taking payment
- Sportsbook odds integration

## Checklist                       (the eight items, ticked before sign-off)
- [x] 1. One business. The chat serves customers or staff; the Staff tab always serves staff.
- [x] 2. At least two business tables plus a change_requests table.
- [x] 3. At least two lookup tools. They only read, and they check their arguments.
- [x] 4. At least one change tool. It only files a request; staff approve or reject it on the Staff tab, and approving applies the change.
- [x] 5. At least one handoff rule in code that runs before the model, with the reason given in the README.
- [x] 6. One kind of sensitive data the app never stores and never sends to the model.
- [x] 7. Instructions that carry the business's facts and include "only state facts that appear in these instructions".
- [x] 8. Five sample conversations, which become the Week 16 evaluation cases.
