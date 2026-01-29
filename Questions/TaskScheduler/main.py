
from enum import Enum
import heapq
import time
from typing import Callable, Dict, List, Optional
import uuid


class TaskStatus(Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"

class RetryPolicy:
    '''
    Encapsulate retry behaviour
    easily replacable with exponential/ jitter/ circuit breaker
    '''
    def __init__(self, max_retries: int = 3, backoff: float = 1.0):
        self.max_retries = max_retries
        self.backoff = backoff

class Task:
    def __init__(
            self,
            fn : Callable,
            *,
            priority: int = 0,
            run_at: float,
            interval : Optional[float] = None, #None => one-time
            dependencies : Optional[List[str]] = None,
            retry_policy : Optional[RetryPolicy] = None
            ):
        self.id = str(uuid.uuid4())
        self.fn = fn
        self.priority = priority
        self.run_at = run_at
        self.interval = interval
        self.dependencies = set(dependencies or [])
        self.retry_policy = retry_policy or RetryPolicy()
        self.attempts = 0
        self.status = TaskStatus.PENDING

    def is_recurring(self) -> bool:
        return self.interval is not None
    
class TaskScheduler:
    '''
    core scheduler:
    - Priority queue
    - Dependency resolution
    - Failure handling
    '''

    def __init__(self):
        self.ready_heap = [] #(run_at, -priority, task_id)
        self.tasks: Dict[str, Task] = {}
        self.completed = set()
        self.failed = set()

    def add_task(self, task: Task):
        self.tasks[task.id] = task
        self._try_schedule(task)

    def _try_schedule(self, task: Task):
        if task.dependencies.issubset(self.completed):
            heapq.heappush(
                self.ready_heap,
                (task.run_at, -task.priority, task.id)
            )
    
    def _execute(self, task:Task):
        task.status = TaskStatus.RUNNING
        try:
            task.fn()
            task.status = TaskStatus.SUCCESS
            self.completed.add(task.id)
        except Exception:
            task.attempts += 1
            if task.attempts <= task.retry_policy.max_retries:
                # retry with backoff
                task.run_at = time.time() + task.retry_policy.backoff
                heapq.heappush(
                    self.ready_heap,
                    (task.run_at, -task.priority, task.id)
                )
            else:
                task.status = TaskStatus.FAILED
                self.failed.add(task.id)

    def run(self):
        '''
        main scheduler loop
        In production -> worker threads / async loop
        '''

        while self.ready_heap:
            run_at, _, task_id = heapq.heappop(self.ready_heap)
            task = self.tasks[task_id]

            #wait until scheduled time
            sleep_time = run_at - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)
            
            self._execute(task)

            #reschedule recurring tasks
            if task.status == TaskStatus.SUCCESS and task.is_recurring():
                task.run_at = time.time() + task.interval
                heapq.heappush(
                    self.ready_heap,
                    (task.run_at, -task.priority, task.id)
                )
            
            # Try to unblock dependent task
            for t in self.tasks.values():
                if task.id in t.dependencies:
                    self._try_schedule(t)