from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    meta_verify_token: str
    META_APP_SECRET: str
    REDIS_URL: str
    meta_access_token: str | None = None
    meta_app_secret: str | None = None

    
    class Config:
        env_file = ".env"


settings = Settings()