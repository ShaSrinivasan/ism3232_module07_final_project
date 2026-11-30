import database


def make_db(tmp_path):
    db_file = str(tmp_path / "test_gridiron.db")
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    # Run create_tables a second time on the same database
    database.create_tables(db_file)

    ratings = database.all_team_ratings(db_file)
    assert len(ratings) == 1
    assert ratings[0]["team_season"] == "2003 Florida State"
    assert len(database.waiting_requests(db_file)) == 0


def test_find_team_rating_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)

    # Exact team_season returns the row dictionary
    row = database.find_team_rating(db_file, "2003 Florida State")
    assert row is not None
    assert row["power_rating"] == 16.30

    # Partial, lowercase, or nonexistent IDs return None
    assert database.find_team_rating(db_file, "Florida State") is None
    assert database.find_team_rating(db_file, "2003 florida state") is None
    assert database.find_team_rating(db_file, "2001 Miami") is None


def test_sql_in_a_team_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)

    # SQL injection payload should be treated as plain text via ? placeholder
    payload = "2003 Florida State' OR '1'='1'; DROP TABLE team_power_ratings; --"
    assert database.find_team_rating(db_file, payload) is None

    # Confirm table and original row are completely intact
    row = database.find_team_rating(db_file, "2003 Florida State")
    assert row is not None
    assert row["team"] == "Florida State"


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)

    req_id = database.add_change_request(
        db_file,
        "Analyst_Sharath",
        "RATING_OVERRIDE",
        "2003 Florida State",
        '{"power_rating": 18.2}',
    )
    assert isinstance(req_id, int)
    assert req_id == 1  # Seed row in schema.sql is ID 1

    saved = database.find_request(db_file, req_id)
    assert saved["status"] == "PENDING"
    assert saved["requester_name"] == "Analyst_Sharath"

    waiting_ids = [r["request_id"] for r in database.waiting_requests(db_file)]
    assert req_id in waiting_ids


def test_approve_changes_the_rating_once(tmp_path):
    db_file = make_db(tmp_path)

    req_id = database.add_change_request(
        db_file,
        "Analyst_Sharath",
        "RATING_OVERRIDE",
        "2003 Florida State",
        '{"power_rating": 19.5}',
    )

    # First approval updates the rating and returns confirmation
    assert database.approve_request(db_file, req_id) == f"Request {req_id} approved."
    assert (
        database.find_team_rating(db_file, "2003 Florida State")["power_rating"] == 19.5
    )

    # Approving a second time does not re-apply and reports already approved
    assert (
        database.approve_request(db_file, req_id)
        == f"Request {req_id} is already approved."
    )
    waiting_ids = [r["request_id"] for r in database.waiting_requests(db_file)]
    assert req_id not in waiting_ids


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    original_rating = database.find_team_rating(db_file, "2003 Florida State")[
        "power_rating"
    ]

    req_id = database.add_change_request(
        db_file,
        "Analyst_Sharath",
        "RATING_OVERRIDE",
        "2003 Florida State",
        '{"power_rating": 99.9}',
    )

    # Rejecting leaves the rating untouched
    assert database.reject_request(db_file, req_id) == f"Request {req_id} rejected."
    assert (
        database.find_team_rating(db_file, "2003 Florida State")["power_rating"]
        == original_rating
    )

    # Cannot approve a request after it has been rejected
    assert (
        database.approve_request(db_file, req_id)
        == f"Request {req_id} was already rejected."
    )
    assert (
        database.find_team_rating(db_file, "2003 Florida State")["power_rating"]
        == original_rating
    )
