from typing import Any, Literal

from pydantic import BaseModel, Field

Role = Literal["client", "contractor"]


class Ok(BaseModel):
    ok: bool = True


class UserUpsertIn(BaseModel):
    max_user_id: str
    username: str | None = None
    full_name: str | None = None


class UserUpsertOut(Ok):
    user_id: int


class ClientPayload(BaseModel):
    task: str
    budget: str
    deadline: str
    contact: str


class ContractorPayload(BaseModel):
    services: str
    experience: str
    prices: str
    contact: str


class RequestIn(BaseModel):
    max_user_id: str
    role: Role
    payload: dict[str, Any]


class RequestOut(Ok):
    request_id: int
    card_text: str


class ChannelMsgIn(BaseModel):
    channel_msg_id: str


class ResponseIn(BaseModel):
    request_id: int
    responder_max_id: str


class ResponseOut(Ok):
    response_id: int
    notify_text: str


class DealIn(BaseModel):
    request_id: int
    client_max_id: str
    contractor_max_id: str


class DealOut(Ok):
    deal_id: int


class ReviewIn(BaseModel):
    deal_id: int
    from_max_id: str
    to_max_id: str
    to_role: Role
    stars: int = Field(ge=1, le=5)
    comment: str | None = None


class ReviewOut(Ok):
    new_score: float | None = None


class RatingView(BaseModel):
    score: float | None
    avg_stars: float
    reviews_count: int
    completed_deals: int
    published_requests: int
    is_newbie: bool


class ReviewView(BaseModel):
    stars: int
    comment: str | None
    to_role: Role
    created_at: str


class ProfileOut(Ok):
    max_user_id: str
    full_name: str | None
    as_client: RatingView
    as_contractor: RatingView
    last_reviews: list[ReviewView]
    profile_text: str


class CardOut(Ok):
    card_text: str
