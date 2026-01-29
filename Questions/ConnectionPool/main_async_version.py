from abc import ABC, abstractmethod
import asyncio
from contextlib import asynccontextmanager
import random
from typing import AsyncGenerator


class AsyncDBConnection(ABC):
    @abstractmethod
    async def connect(self) -> None:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass

    @abstractmethod
    async def is_valid(self) -> bool:
        pass


class FakeAsyncDBConnection(AsyncDBConnection):
    def __init__(self):
        self.connected = False

    async def connect(self) -> None:
        await asyncio.sleep(0.01)  # simulate network latency
        self.connected = True

    async def close(self) -> None:
        self.connected = False

    async def is_valid(self) -> bool:
        await asyncio.sleep(0)  # yield control
        return self.connected and random.random() > 0.05

class AsyncConnectionFactory:
    async def create(self) -> AsyncDBConnection:
        conn = FakeAsyncDBConnection()
        await conn.connect()
        return conn
    
class AsyncSingleton:
    _instance = None
    _lock = asyncio.Lock()

    @classmethod
    async def get_instance(cls, *args, **kwargs):
        async with cls._lock:
            if cls._instance is None:
                cls._instance = cls(*args, **kwargs)
        return cls._instance
    

class AsyncConnectionPool:
    def __init__(self, max_size: int, factory: AsyncConnectionFactory):
        self._pool = asyncio.Queue(maxsize=max_size)
        self._factory = factory
        self._initialized = False
        self._init_lock = asyncio.Lock()

    async def _initialize(self):
        async with self._init_lock:
            if self._initialized:
                return
            for _ in range(self._pool.maxsize):
                conn = await self._factory.create()
                await self._pool.put(conn)
            self._initialized = True

    async def _get_connection(self, timeout: float) -> AsyncDBConnection:
        await self._initialize()

        try:
            conn = await asyncio.wait_for(self._pool.get(), timeout)
        except asyncio.TimeoutError:
            raise TimeoutError("No available connections")

        if not await conn.is_valid():
            await conn.close()
            conn = await self._factory.create()

        return conn

    async def _release_connection(self, conn: AsyncDBConnection) -> None:
        if await conn.is_valid():
            await self._pool.put(conn)
        else:
            await conn.close()
            await self._pool.put(await self._factory.create())

    @asynccontextmanager
    async def acquire(self, timeout: float = 2.0) -> AsyncGenerator[AsyncDBConnection, None]:
        conn = await self._get_connection(timeout)
        try:
            yield conn
        finally:
            await self._release_connection(conn)

async def run_query():
    pool = await AsyncSingleton.get_instance(
        max_size=5,
        factory=AsyncConnectionFactory()
    )

    async with pool.acquire(timeout=1.0) as conn:
        print("Using async connection:", conn)

# async def worker(i):
#     pool = await AsyncSingleton.get_instance(5, AsyncConnectionFactory())
#     async with pool.acquire():
#         print(f"Task {i} got connection")


# async def main():
#     await asyncio.gather(*(worker(i) for i in range(20)))


# asyncio.run(main())


asyncio.run(run_query())
