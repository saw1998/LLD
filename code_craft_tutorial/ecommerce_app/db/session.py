"""
Database Session Management.

Why this design:
- Async engine for non-blocking I/O (scalability)
- Connection polling prevents connection exhaustion
- Context manager ensures proper cleanup
- Dependency injection compatible
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from app.core.config import get_settings


settings = get_settings()

# create async engine with connection pooling
engine = create_async_engine(
    settings.database_url,

    # Pool configuration for production scalability
    pool_size = settings.DATABASE_POOL_SIZE,
    max_overflow = settings.DATABASE_MAX_OVERFLOW,
    pool_timeout = settings.DATABASE_POOL_TIMEOUT,
    pool_pre_ping = True, #verify connection before use (handles stale connections)
    echo = settings.DEBUG, #sql logging in debug mode only
)

# Session factory - create new session with consistent config
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False, #prevents lazy loading issues after commit, after commit do not treat data as stale and make other query lazily
    autocommit=False, 
    autoflush=False, #explicit flush for predectable behaviour
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Database session dependency.

    Why generator pattern:
    - Automatic cleanup via finally block
    - works with fastapi's dependency injection
    - Session is scoped to request lifecycle
    - Rollback on exception prevents partial commits
    """

    session = AsyncSessionLocal()
    try:
        yield session
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager for use outside of request context.
    Useful for background tasks, CLI commands, test
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
        
