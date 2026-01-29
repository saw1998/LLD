
from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ChannelType(Enum):
    EMAIL  = "email"
    SMS = "sms"

@dataclass
class Notification:
    id : str
    message : str
    title : str
    recipient : str
    channelType : ChannelType

@dataclass
class NotificationResult:
    success : bool

class NotificationHandler(ABC):
    @abstractmethod
    async def send(self, notification : Notification) -> NotificationResult :
        pass

    @abstractmethod
    def validate(self, notification : Notification) -> bool:
        pass

class EmailHandler(NotificationHandler):
    async def send(self, notification: Notification) -> NotificationResult:
        self.validate(notification)
        print(f"sending email to {notification.recipient}")
        await asyncio.sleep(0.5)
        return NotificationResult(True)
    
    def validate(self, notification: Notification) -> bool:
        return True

class SmsHandler(NotificationHandler):
    async def send(self, notification: Notification) -> NotificationResult:
        self.validate(notification)
        print(f"sending sms to {notification.recipient}")
        await asyncio.sleep(0.5)
        return NotificationResult(True)
    
    def validate(self, notification: Notification) -> bool:
        return True

class NotificationHandlerFactory:
    @classmethod
    def get_handler(cls, channel : ChannelType):
        match channel:
            case ChannelType.EMAIL:
                return EmailHandler()
            case ChannelType.SMS:
                return SmsHandler()



class NotificationService:
    def __init__(self, notificationFactory: Optional[NotificationHandlerFactory]):
        self.notificationFactory : NotificationHandlerFactory = notificationFactory or NotificationHandlerFactory()


    async def send_with_retry(self, notification: Notification) -> NotificationResult :
        handler = self.notificationFactory.get_handler(notification.channelType)
        
        await handler.send(notification)



async def main():
    notification = Notification("1", "hello there", title="Invite", recipient="sachin@gmail.com", channelType=ChannelType.EMAIL)

    notification_service = NotificationService() 
    await notification_service.send_with_retry(notification)

if __name__ == "__main__":
    asyncio.run(main())