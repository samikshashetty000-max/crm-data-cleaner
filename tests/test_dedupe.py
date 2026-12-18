from crm_cleaner.dedupe import dedupe, group_duplicates, merge_group


def row(**kw):
    base = {"first_name": "", "last_name": "", "email": "", "phone": "", "company": "", "country": "", "updated_at": ""}
    return {**base, **kw}


def test_groups_by_email():
    rows = [row(email="a@example.com"), row(email="b@example.com"), row(email="a@example.com")]
    assert group_duplicates(rows) == [[0, 2], [1]]


def test_phone_match_needs_same_last_name():
    rows = [
        row(last_name="Chen", phone="+14155550132"),
        row(last_name="Chen", phone="+14155550132"),
        row(last_name="Patel", phone="+14155550132"),  # shared office line, different person
    ]
    assert group_duplicates(rows) == [[0, 1], [2]]


def test_transitive_matching():
    rows = [
        row(last_name="Chen", email="a@example.com"),
        row(last_name="Chen", email="a@example.com", phone="+14155550132"),
        row(last_name="Chen", phone="+14155550132"),
    ]
    assert group_duplicates(rows) == [[0, 1, 2]]


def test_merge_prefers_newest_and_fills_gaps():
    old = row(first_name="Ava", email="a@example.com", phone="+14155550132", company="Contoso", updated_at="2026-01-01")
    new = row(first_name="Ava", email="a@example.com", company="Contoso Ltd", updated_at="2026-06-01")
    merged = merge_group([old, new])
    assert merged["company"] == "Contoso Ltd"  # newest wins
    assert merged["phone"] == "+14155550132"  # gap filled from older row
    assert merged["updated_at"] == "2026-06-01"


def test_dedupe_returns_only_real_groups():
    rows = [row(email="a@example.com"), row(email="a@example.com"), row(email="b@example.com")]
    merged, groups = dedupe(rows)
    assert len(merged) == 2
    assert groups == [[0, 1]]
