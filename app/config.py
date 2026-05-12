from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://spetsy:spetsy@localhost:5432/spetsy"
    api_key: str = "change-me"
    salebot_base: str = "https://chatter.salebot.pro"
    salebot_api_key: str = ""

    max_bot_token: str = ""
    max_channel_id: str = ""
    max_webhook_secret: str = ""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    def model_post_init(self, __context) -> None:
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://") and "+asyncpg" not in url:
            url = "postgresql+asyncpg://" + url[len("postgresql://"):]
        if "?" in url:
            base, _, query = url.partition("?")
            params = [p for p in query.split("&") if not p.startswith("sslmode=")]
            url = base + ("?" + "&".join(params) if params else "")
        self.database_url = url


settings = Settings()
