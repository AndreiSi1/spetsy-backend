from app.db.models import RatingCache, Request, Review, User
from app.services.rating import MIN_REVIEWS_FOR_SCORE


def _rating_badge(rc: RatingCache | None) -> str:
    if rc is None or rc.reviews_count < MIN_REVIEWS_FOR_SCORE:
        return "🆕 Новичок"
    return f"⭐ {rc.avg_stars:.1f} ({rc.reviews_count}) · 🧾 {rc.completed_deals} сделок"


def render_request_card(request: Request, author: User, author_rating: RatingCache | None) -> str:
    p = request.payload or {}
    badge = _rating_badge(author_rating)
    name = author.full_name or author.username or f"id{author.max_user_id}"

    if request.role == "client":
        body = (
            f"🧑‍💼 ЗАКАЗ\n\n"
            f"📌 Задача: {p.get('task', '—')}\n"
            f"💰 Бюджет: {p.get('budget', '—')}\n"
            f"⏰ Срок: {p.get('deadline', '—')}\n"
            f"📞 Контакт: {p.get('contact', '—')}"
        )
    else:
        body = (
            f"🔧 ПРЕДЛОЖЕНИЕ УСЛУГ\n\n"
            f"🛠 Услуги: {p.get('services', '—')}\n"
            f"🎓 Опыт: {p.get('experience', '—')}\n"
            f"💵 Цены: {p.get('prices', '—')}\n"
            f"📞 Контакт: {p.get('contact', '—')}"
        )

    return f"{body}\n\n👤 {name} · {badge}\n#заявка_{request.id}"


def render_profile(
    user: User,
    as_client: RatingCache,
    as_contractor: RatingCache,
    last_reviews: list[Review],
) -> str:
    name = user.full_name or user.username or f"id{user.max_user_id}"
    lines = [f"👤 Профиль: {name}", ""]

    for label, rc in (("Как заказчик", as_client), ("Как подрядчик", as_contractor)):
        lines.append(f"▸ {label}: {_rating_badge(rc)}")
        lines.append(
            f"   заявок: {rc.published_requests} · откликов: {rc.responses_cnt} · "
            f"отзывов: {rc.reviews_count}"
        )
        if rc.score is not None:
            lines.append(f"   score: {rc.score}")
        lines.append("")

    if last_reviews:
        lines.append("Последние отзывы:")
        for r in last_reviews[:3]:
            stars = "⭐" * r.stars
            comment = (r.comment or "").strip()
            tail = f" — {comment}" if comment else ""
            lines.append(f"  {stars} ({r.to_role}){tail}")

    return "\n".join(lines).rstrip()
