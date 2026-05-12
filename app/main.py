from fastapi import FastAPI

from app.routers import deals, profile, requests, responses, reviews, users, webhooks

app = FastAPI(title="Spetsy Rating Backend", version="0.1.0")

app.include_router(users.router)
app.include_router(requests.router)
app.include_router(responses.router)
app.include_router(deals.router)
app.include_router(reviews.router)
app.include_router(profile.router)
app.include_router(webhooks.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
