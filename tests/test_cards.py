from types import SimpleNamespace

from app.services.cards import render_profile, render_request_card


def _req(role, payload, rid=1):
    return SimpleNamespace(id=rid, role=role, payload=payload)


def _user(name="Alice", uid="u1"):
    return SimpleNamespace(full_name=name, username=None, max_user_id=uid)


def _rc(**kw):
    base = dict(
        avg_stars=0.0,
        reviews_count=0,
        completed_deals=0,
        published_requests=0,
        responses_cnt=0,
        score=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_client_card_newbie():
    card = render_request_card(
        _req("client", {"task": "Сайт", "budget": "50000", "deadline": "2 недели", "contact": "@a"}),
        _user(),
        _rc(),
    )
    assert "ЗАКАЗ" in card
    assert "Сайт" in card
    assert "Новичок" in card
    assert "#заявка_1" in card


def test_contractor_card_with_rating():
    card = render_request_card(
        _req("contractor", {"services": "Плитка", "experience": "10 лет", "prices": "от 1000", "contact": "@b"}),
        _user("Боб"),
        _rc(avg_stars=4.7, reviews_count=23, completed_deals=12),
    )
    assert "ПРЕДЛОЖЕНИЕ" in card
    assert "4.7" in card and "(23)" in card and "12 сделок" in card


def test_profile_both_roles():
    text = render_profile(
        _user("Ева"),
        _rc(avg_stars=4.5, reviews_count=5, completed_deals=3, published_requests=4, score=75.3),
        _rc(),
        [],
    )
    assert "Ева" in text
    assert "Как заказчик" in text
    assert "Как подрядчик" in text
    assert "score: 75.3" in text
