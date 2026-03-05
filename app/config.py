from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    secret_key: str = "change-me"
    anthropic_api_key: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
