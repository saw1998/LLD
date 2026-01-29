from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    '''
    Application settings loaded from environment variable.
    
    Using Pydantic BaseSettings provides:
    1. Automatic env var loading
    2. Type coercion and validation
    3. Default values with override capability
    '''

    # Application
    APP_NAME : str = "E-Commerce API"
    APP_VERSION : str = "1.0.0"
    DEBUG : bool = True 

    # Database - Using explicit naming for clarity
    DATABASE_HOST : str = "localhost"
    DATABASE_PORT : int = 5432
    DATABASE_USER : str = "postgres"
    DATABASE_PASSWORD : str = ""
    DATABASE_NAME : str = "ecommerce"


    # Connection pool settings - Critical for scalability
    DATABASE_POOL_SIZE : int = 5       #Base connections
    DATABASE_MAX_OVERFLOW : int = 10   #Additional connections under load
    DATABASE_POOL_TIMEOUT : int = 30   #Wait time for connection

    # Security
    SECRET_KEY : str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES : int = 30
    ALGORITHM : str = "HS256"

    # Pagination defaults - Prevents unbounded queries
    DEFAULT_PAGE_SIZE : int = 20
    MAX_PAGE_SIZE : int = 100

    @property
    def database_url(self) -> str:
        '''
        Construct database URL.
        Using property ensures URL is always current with settings
        '''

        return (
            f"postgresql+asyncpg://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )

    @property
    def sync_database_url(self) -> str:
        """Synchronous URL for Alembic migrations."""
        return (
            f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


@lru_cache()
def get_settings() -> Settings:
    '''
    Cache settings instance.

    WHY LRU CACHE:
    - Settings are loaded once and reused
    - Prevents repeated file I/O and parsing
    - Thread-safe singleton pattern
    '''
    return Settings()