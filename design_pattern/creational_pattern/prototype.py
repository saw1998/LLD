'''
5. Prototype Pattern
Concept: Creates new objects by copying an existing object (the prototype).
Use Case: When object creation is costly (e.g., database loading) and you need a similar object efficiently.

Thread Safety: The standard copy.deepcopy in Python is not atomic. If Thread A is copying an object while Thread B is modifying it, the copy might be corrupted. You need to lock the object being copied during the read.
'''

import threading
import copy
import time


class Prototype:
    def __init__(self):
        self._lock = threading.Lock()
        self.data = [1, 2, 3]
        self.config = {"theme": "dark"}

    def clone(self):
        with self._lock:
            clone = Prototype()
            clone.data = copy.deepcopy(self.data)
            clone.config = copy.deepcopy(self.config)
            return clone

    def update_data(self, new_val):
        with self._lock:
            time.sleep(0.1)
            self.data.append(new_val)

# Usage
original = Prototype()

def worker_modify():
    original.update_data(99)

def worker_clone():
    # If not locked, this might copy while data is being appended
    cloned_obj = original.clone()
    print(f"Cloned Data: {cloned_obj.data}")

t1 = threading.Thread(target=worker_modify)
t2 = threading.Thread(target=worker_clone)

t1.start()
t2.start()
t1.join()
t2.join()