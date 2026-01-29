
import threading
from typing import Optional


class ThreadSafeSingleton:
    _instance : Optional['ThreadSafeSingleton'] = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance: #for parallel execution
            with cls._lock: 
                if not cls._instance: #double check inside lock
                    cls._instance = super().__new__(cls)
        return cls._instance
        
    def __init__(self, value: str):
        if not hasattr(self, '_initialized'):
            self.value = value
            self._initialized = True


def test_singleton(value: str):
    singleton = ThreadSafeSingleton(value)
    print(f"Instance value: {singleton.value}")

# simulate threads
t1 = threading.Thread(target=test_singleton, args=("Foo", ))
t2 = threading.Thread(target=test_singleton, args=("Bar", ))

t1.start()
t2.start()

t1.join()
t2.join()