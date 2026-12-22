from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: SecretStr
    keycloak_issuer: str = "http://localhost:8080/auth/realms/torquemind"
    keycloak_audience: str = "torquemind-api"


@lru_cache
def get_settings() -> Settings:
    return Settings()
