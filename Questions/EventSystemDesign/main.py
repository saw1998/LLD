
from abc import ABC, abstractmethod
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
import time
from typing import Dict, List, Type
import uuid


@dataclass(frozen=True)
class Event:
    '''base class for all event. Immutable for thread safety'''
    event_id : str = field(default_factory=lambda : str(uuid.uuid4()))
    timestamp : datetime = field(default_factory=datetime.now)

class EventListner(ABC):
    '''interface fro any component that wants to listen to events'''

    @abstractmethod
    def handle(self, event: Event) -> None:
        pass

# Event bus (pub/sub engine)

class EventBus:
    """
    Central dispatcher.
    Features: Thead-safe, error-handling, decoupled
    """

    def __init__(self, max_workers: int = 5):
        self._subscribers : Dict[Type[Event], List[EventListner]] = defaultdict(list)
        # thread pool for asynchronous execution (scalability)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    def subscribe(self, event_type : Type[Event], listner: EventListner) -> None:
        if not issubclass(event_type, Event):
            raise ValueError("Invalid event type")

        self._subscribers[event_type].append(listner)
        print(f"subscriber added for event_type: {event_type}")
    
    def publish(self, event: Event) -> None:
        listners = self._subscribers.get(type(event), [])

        if not listners:
            return
        
        for listner in listners:
            # offload processing to a saperate thread
            self._executor.submit(self._safe_handle, listner, event)

    def _safe_handle(self, listner: EventListner, event: Event) -> None:
        try:
            listner.handle(event)
        except Exception as e:
            print(f"error while handling event {event} in listner {listner}")
    
    def shutdown(self):
        self._executor.shutdown(wait=True)

# Domain implementation

@dataclass(frozen=True)
class OrderPlacedEvent(Event):
    order_id : str = field(default_factory=lambda:str(uuid.uuid4()))
    amount : float = 0.0

@dataclass(frozen=True)
class PaymentReceivedEvent(Event):
    order_id : str = ""
    payment_ref : str = ""

# Listners
class EmailNotificationService(EventListner):
    def handle(self, event: Event) -> None:
        if isinstance(event, OrderPlacedEvent):
            time.sleep(0.1)
            print("evnet handled in email notification service")

class InventoryService(EventListner):
    def handle(self, event: Event) -> None:
        if isinstance(event, OrderPlacedEvent):
            print("evnet handled in inventory service")

class AnalyticsService(EventListner):
    def handle(self, event: Event) -> None:
        if isinstance(event, PaymentReceivedEvent):
            print("evnet handled in Analytics service")

class RiskyService(EventListner):
    """Simulates a service that crashes to test failure handling."""
    def handle(self, event: Event) -> None:
        raise ConnectionError("Database went away!")
        

if __name__ == "__main__":
    bus = EventBus(max_workers=3)

    # initialize services
    email_service = EmailNotificationService()
    inventory_service = InventoryService()
    analytics_service = AnalyticsService()
    risky_service = RiskyService()

    # subscribe
    bus.subscribe(OrderPlacedEvent, email_service)
    bus.subscribe(OrderPlacedEvent, inventory_service)
    bus.subscribe(OrderPlacedEvent, analytics_service)
    bus.subscribe(OrderPlacedEvent, risky_service) # this will fail

    bus.subscribe(PaymentReceivedEvent, analytics_service)

    # Trigger events
    print("/n--------- Publishing OrderPlaced ------")
    order = OrderPlacedEvent(order_id="order-123", amount=99.99)
    bus.publish(order)

    print("\n--- Publishing PaymentReceived ---")
    payment = PaymentReceivedEvent(order_id="ORD-123", payment_ref="PAY-999")
    bus.publish(payment)

    # 5. Cleanup
    # In a real app, this runs until the process dies. 
    # Here we wait for threads to finish for the demo.
    bus.shutdown()
