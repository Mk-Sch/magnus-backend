from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import PostgresDsn, SecretStr

class Settings(BaseSettings):
    PROJECT_NAME: str = "Magnus POS API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Seguridad JWT
    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Base de datos Asíncrona (driver asyncpg)
    DATABASE_URL: PostgresDsn

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

settings = Settings()