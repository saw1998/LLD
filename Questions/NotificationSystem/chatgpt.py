
from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass
from enum import Enum, auto
import heapq
from typing import Dict, Optional, Type


class ChannelType(Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    SLACK = "slack"

@dataclass(frozen=True)
class Notification:
    channel : ChannelType
    recipient : str
    message : str
    priority : int = 5
    retries : int = 0

# strategy pattern

class NotificationChannel(ABC):
    registry : Dict[ChannelType, Type["NotificationChannel"]] = {}

    def __init_subclass__(cls, channel_type : ChannelType, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        NotificationChannel.registry[channel_type] = cls

    @abstractmethod
    async def send(self, notification: Notification) -> None:
        pass

class EmailNotification(NotificationChannel, channel_type=ChannelType.EMAIL):
    async def send(self, notification : Notification) -> None:
        await asyncio.sleep(0.1)
        print(f"[Email] {notification.recipient} : {notification.message}")

class SlackNotification(NotificationChannel, channel_type=ChannelType.SLACK):
    async def send(self, notification : Notification) -> None:
        await asyncio.sleep(0.1)
        print(f"[Slack] {notification.recipient} : {notification.message}")

class NotificationFactory:
    @staticmethod
    def get_channel(channel_type: ChannelType) -> NotificationChannel:
        if channel_type not in NotificationChannel.registry:
            raise ValueError("Unsupported Channel")
        return NotificationChannel.registry[channel_type]()

# priority queue (high throughput)

class PriorityNotificationQueue:
    def __init__(self):
        self._queue = []
        self._counter = 0
        self._lock = asyncio.Lock()

    async def put(self, notification : Notification):
        async with self._lock:
            heapq.heappush(self._queue, (notification.priority, self._counter, notification))
            self._counter += 1

    async def get(self) -> Optional[Notification]:
        async with self._lock:
            if not self._queue:
                return None
            return heapq.heappop(self._queue)[2]

class DeadLetterQueue:
    def __init__(self):
        self.failed = []
        self._lock = asyncio.Lock()
    
    async def push(self, notification: Notification, reason :Exception):
        async with self._lock:
            self.failed.append((notification, str(reason)))

# Notification worker

MAX_RETRIES = 3
BASE_BACKOFF_SECONDS = 0.5
MAX_BACKOFF_SECONDS = 30

def compute_backoff(retries : int) -> float:
    delay = BASE_BACKOFF_SECONDS * (2 ** retries)
    return min(delay, MAX_BACKOFF_SECONDS)

class NotificationWorker:
    def __init__(self, queue : PriorityNotificationQueue, dlq : DeadLetterQueue):
        self.queue = queue
        self.dlq = dlq

    async def process(self):
        while True:
            notification = await self.queue.get()
            if not notification:
                await asyncio.sleep(0.1)
                continue

            try:
                channel = NotificationFactory.get_channel(notification.channel)
                await channel.send(notification)
            except Exception as e:
                if notification.retries < MAX_RETRIES:
                    
                    backoff = compute_backoff(notification.retries)

                    retry_notification = Notification(
                        **notification.__dict__,
                        retries=notification.retries + 1
                    )

                    await self.queue.put(retry_notification)
                else :
                    await self.dlq.push(notification, e)


# High throughput (multiple worker)

async def start_workers(queue, dlq, count=5):
    workers = [
        NotificationWorker(queue, dlq).process()
        for _ in range(count)
    ]
    await asyncio.gather(*workers)