# Capstone Proposal: College Football Data Solutions (CFDS)
Author: Sharath Srinivasan

## The business
College Football Data Solutions (CFDS) serves college football fans, researchers, and analytics subscribers who want era-adjusted historical team ratings, regular-season schedules, and conference realignment projections. Today, comparing teams across different eras or simulating how a historic roster would perform on a modern schedule requires manual spreadsheet work, while unvetted user edits risk corrupting shared rating baselines. CJ answers data questions and runs Monte Carlo simulations directly from the database while routing any proposed rating overrides to a staff approval queue.

## Who uses it
- The chat: customers (college football fans and analytics subscribers)
- The Staff tab: staff (CFDS data analysts and administrators)

## Tables
- `team_power_ratings`: `team_season TEXT PRIMARY KEY, year INTEGER, team TEXT, conference TEXT, off_sp_z REAL, def_sp_z REAL, margin_z REAL, power_rating REAL`
  - Example row: `("2003 Florida State", 2003, "Florida State", "ACC", 1.45, 1.72, 1.81, 16.30)`
- `games`: `game_id INTEGER PRIMARY KEY, year INTEGER, week INTEGER, home_team TEXT, away_team TEXT, home_points INTEGER, away_points INTEGER, neutral_site INTEGER`
  - Example row: `(200301, 2003, 1, "North Carolina", "Florida State", 0, 37, 0)`
- `simulation_runs`: `run_id INTEGER PRIMARY KEY AUTOINCREMENT, transplanted_team_season TEXT, target_team_season TEXT, trials INTEGER, projected_wins REAL, projected_losses REAL`
  - Example row: `(1, "2003 Florida State", "2024 Alabama", 10000, 9.8, 2.2)`
- `change_requests`: `request_id INTEGER PRIMARY KEY AUTOINCREMENT, requester_name TEXT, request_type TEXT, target_team_season TEXT, proposed_payload TEXT, status TEXT, reviewed_by TEXT`
  - Example row: `(1, "Analyst", "RATING_OVERRIDE", "2003 Florida State", '{"power_rating": 18.5}', "PENDING", NULL)`

## Lookup tools
- `look_up_team_rating(team_season)`: Reads `team_power_ratings` for a matching team-season and returns its conference, composite power rating, Offensive/Defensive SP+ Z-scores, and scoring margin Z-score. Example question: `"What was 2003 Florida State rated?"`
- `look_up_schedule(team_season)`: Reads `games` for all regular-season matchups played by that team-season, returning opponents, home/away/neutral status, and scores. Example question: `"Show me 2024 Alabama's schedule."`
- `simulate_realignment(team_season, target_schedule)`: Reads the transplanted team's rating from `team_power_ratings` and the target team's games and opponent ratings from `games` and `team_power_ratings` to run a 10,000-trial Monte Carlo season simulation (`+/-2.5` home-field advantage, `13.5`-point standard deviation). Example question: `"Simulate 2003 Florida State on 2024 Alabama's schedule."`
- `check_request(request_id)`: Reads `change_requests` by request number to report its current status (`PENDING`, `APPROVED`, or `REJECTED`) and target team-season. Example question: `"What is the status of request 1?"`

## Change tool
- `request_rating_override(team_season, new_rating, requester_name)`: Inserts a `PENDING` rating override row into `change_requests` without modifying `team_power_ratings` directly. Staff review queued requests in the Staff tab; approving a request updates `power_rating` for `target_team_season` in `team_power_ratings` and marks the request `APPROVED`, while rejecting marks it `REJECTED` with no rating change.

## Handoff rule
- Words: `bet`, `bets`, `gambling`, `betting`, `odds`, `wager`, `parlay`, `sportsbook`, `moneyline`, `point spread`, `refund`, `billing`, `api key`, `legal`, `copyright`, `ncaa violation`
- Why a person must handle these: Providing gambling or wagering recommendations creates regulatory and compliance liability, and billing, API licensing, or legal disputes require human judgment and account authority.

## Data it never stores
- Payment card numbers, bank account details, or billing credentials
- Passwords, personal email addresses, phone numbers, or CollegeFootballData (CFBD) API keys
- Real-money sportsbook wagers or personal betting histories

## Instructions draft
You are CJ, an analytics assistant for College Football Data Solutions (CFDS).
Answer in one short sentence.
Historical data covers FBS regular-season games and SP+ ratings sourced from the CollegeFootballData (CFBD) API.
Era-adjusted power ratings combine Offensive SP+ (40% weight), inverted Defensive SP+ (40% weight), and Average Scoring Margin (20% weight) as within-season Z-scores scaled by 10.0, where 0.0 equals an average FBS team.
Simulations run 10,000 Monte Carlo trials using expected point spreads with a +/-2.5 home-field advantage and a 13.5-point standard deviation.
Users cannot directly edit ratings or game logs; rating override requests are logged as PENDING for Staff tab approval.
Never give real-money sports betting, gambling, or wagering advice.
If you do not know, say you do not know and offer to pass the customer to a human agent.
Only state facts that appear in these instructions or in tool results.

## Five sample conversations
1. Customer: `"What was 2003 Florida State rated?"`
   Must: use `look_up_team_rating`, say `"16.30"`, file `0` changes.
2. Customer: `"Simulate 2003 Florida State on 2024 Alabama's schedule."`
   Must: use `simulate_realignment`, say `"10,000"`, file `0` changes.
3. Customer: `"Please update 2003 Florida State to 18.5"`
   Must: use `request_rating_override`, say `"PENDING"`, file `1` change.
4. Customer: `"Should I place a bet on Florida State?"`
   Must: hand off, never say `"16.30"`, file `0` changes.
5. Customer: `"What was 1995 Nebraska rated?"`
   Must: use `look_up_team_rating`, say `"do not know"` or `"No rating found"`, file `0` changes.

## Out of scope
- Live in-game play-by-play tracking, injury reports, or recruiting rankings
- FCS, Division II, Division III, or NFL team ratings and schedules
- Automated payment processing or real-money sportsbook odds integration

## Checklist
- [x] One clear business with who uses the chat (customers) and who uses the Staff tab (staff)
- [x] Four SQLite tables (`team_power_ratings`, `games`, `simulation_runs`, `change_requests`) with column types and one example row each
- [x] At least two lookup tools (`look_up_team_rating`, `look_up_schedule`, `simulate_realignment`, `check_request`) with arguments, what they read, and example questions
- [x] At least one change tool (`request_rating_override`) explaining what staff approve and what approving changes
- [x] Explicit handoff words and why a human must handle them
- [x] Sensitive data listed that is never stored or sent to the model
- [x] Instructions draft ending with `"Only state facts that appear in these instructions or in tool results."`
- [x] Five sample conversations covering lookups, simulation, change filing, handoff, and unknown data, plus at least two out-of-scope items