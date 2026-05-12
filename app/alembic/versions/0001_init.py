"""init

Revision ID: 0001_init
Revises:
Create Date: 2026-04-23
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("max_user_id", sa.String(64), nullable=False, unique=True),
        sa.Column("username", sa.String(128)),
        sa.Column("full_name", sa.String(256)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_max_user_id", "users", ["max_user_id"])

    op.create_table(
        "requests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("author_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="open"),
        sa.Column("payload", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("channel_msg_id", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("role in ('client','contractor')", name="ck_requests_role"),
        sa.CheckConstraint(
            "status in ('open','in_progress','done','cancelled')", name="ck_requests_status"
        ),
    )
    op.create_index("ix_requests_author_id", "requests", ["author_id"])

    op.create_table(
        "responses",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("request_id", sa.Integer, sa.ForeignKey("requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("responder_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("request_id", "responder_id", name="uq_response_request_responder"),
    )
    op.create_index("ix_responses_request_id", "responses", ["request_id"])
    op.create_index("ix_responses_responder_id", "responses", ["responder_id"])

    op.create_table(
        "deals",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("request_id", sa.Integer, sa.ForeignKey("requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contractor_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status in ('active','completed','cancelled')", name="ck_deals_status"),
    )
    op.create_index("ix_deals_request_id", "deals", ["request_id"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("deal_id", sa.Integer, sa.ForeignKey("deals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("to_user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("to_role", sa.String(16), nullable=False),
        sa.Column("stars", sa.SmallInteger, nullable=False),
        sa.Column("comment", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("deal_id", "from_user_id", name="uq_review_deal_from"),
        sa.CheckConstraint("stars between 1 and 5", name="ck_review_stars"),
        sa.CheckConstraint("to_role in ('client','contractor')", name="ck_review_role"),
    )
    op.create_index("ix_reviews_deal_id", "reviews", ["deal_id"])
    op.create_index("ix_reviews_to_user_id", "reviews", ["to_user_id"])

    op.create_table(
        "rating_cache",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role", sa.String(16), primary_key=True),
        sa.Column("avg_stars", sa.Float, nullable=False, server_default="0"),
        sa.Column("reviews_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("completed_deals", sa.Integer, nullable=False, server_default="0"),
        sa.Column("published_requests", sa.Integer, nullable=False, server_default="0"),
        sa.Column("responses_cnt", sa.Integer, nullable=False, server_default="0"),
        sa.Column("score", sa.Float),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    for t in ("rating_cache", "reviews", "deals", "responses", "requests", "users"):
        op.drop_table(t)
