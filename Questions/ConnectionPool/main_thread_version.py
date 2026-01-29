

from abc import ABC, abstractmethod
from contextlib import contextmanager
from queue import Empty, Queue
import random
import threading
import time
from typing import Generator


class DBConnection(ABC):
    @abstractmethod
    def connect(self) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def is_valid(self) -> bool:
        pass


class FakeDBConnection(DBConnection):
    def __init__(self):
        self.connected = False
    
    def connect(self) -> None:
        time.sleep(0.1) #simulate latency
        self.connected = True
    
    def close(self) -> None:
        self.connected = False
    
    def is_valid(self) -> bool:
        # simulate random failure
        return self.connected and random.random() > 0.05
        # return self.connected

class ConnectionFactory:
    def create(self) -> DBConnection:
        conn = FakeDBConnection()
        conn.connect()
        return conn


class SingletonMeta(type):
    _instance = {}
    _lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instance:
            with cls._lock:
                if cls not in cls._instance:
                    cls._instance[cls] = super().__call__(*args, **kwargs)
        return cls._instance[cls] 

# Connection pool (object pool + resource management)

class ConnectionPool(metaclass = SingletonMeta):
    def __init__(self, max_size: int, factory: ConnectionFactory):
        self._pool = Queue(maxsize=max_size)
        self._factory = factory

        for _ in range(max_size):
            self._pool.put(self._factory.create())
    
    def _get_connection(self, timeout: float) -> DBConnection:
        try:
            conn = self._pool.get(timeout=timeout)
        except Empty:
            raise TimeoutError("No available connections")
        
        if not conn.is_valid():
            conn.close()
            conn = self._factory.create()
        return conn

    def _release_connection(self, conn: DBConnection) -> None:
        if conn.is_valid():
            self._pool.put(conn)
        else:
            conn.close()
            self._pool.put(self._factory.create())
    
    @contextmanager
    def acquire(self, timeout : float = 2.0) -> Generator[DBConnection, None, None] :
        conn = self._get_connection(timeout)
        try:
            yield conn
        finally:
            self._release_connection(conn)

# usage example

def run_query():
    pool = ConnectionPool(max_size=5, factory=ConnectionFactory())

    with pool.acquire(timeout=1.0) as conn:
        print("Using connection: ", conn)

if __name__ == "__main__":
    run_query()