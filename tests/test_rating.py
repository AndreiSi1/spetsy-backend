from app.services.rating import compute_score


def test_no_reviews_zero():
    assert compute_score(0.0, 0, 0, 0) == 0.0


def test_perfect_stars_no_activity():
    # 0.7 * 100 + 0.3 * 0 = 70
    assert compute_score(5.0, 0, 0, 0) == 70.0


def test_mid_stars_with_activity():
    # 0.7 * ((3-1)/4*100) = 35; activity = 2*2 + 3 + 0.5*4 = 9 → 0.3*9 = 2.7
    assert compute_score(3.0, 2, 3, 4) == round(35 + 2.7, 1)


def test_activity_capped_at_100():
    # activity huge → capped at 100 → 0.3*100 = 30
    assert compute_score(5.0, 100, 100, 100) == 100.0


def test_rounding_one_decimal():
    score = compute_score(4.3, 1, 1, 1)
    assert score == round(score, 1)
