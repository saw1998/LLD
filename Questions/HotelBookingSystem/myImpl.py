
from collections import defaultdict
from dataclasses import dataclass, field
import threading
from typing import Dict, List, Optional
import uuid


@dataclass(frozen=True)
class User:
    id : str = field(default_factory=lambda: str(uuid.uuid4()))
    name : str = ""
    email : str = ""

# 1-24
# [start_time, end_time)

@dataclass(frozen=True)
class BookSlot:
    date : int
    start_time : int
    end_time : int

    def __lt__(self, other: 'BookSlot') -> bool:
        if self.date == other.date:
            return self.start_time < other.start_time
        return self.date < other.date

'''
[st, ed] [st, ed] [st, ed]
'''
@dataclass
class Hotel:
    name : str
    address : str
    book_slots : Dict[int, list[BookSlot]] = field(default_factory=lambda:defaultdict(list))
    id : str = field(default_factory=lambda: str(uuid.uuid4()))

    def is_available(self, slot : BookSlot) -> bool:
        book_slots = self.book_slots.get(slot.date, None)
        if not book_slots:
            return True
        
        for book_slot in book_slots:
            if book_slot.start_time <= slot.start_time and book_slot.end_time > slot.start_time:
                return False
            if book_slot.start_time < slot.end_time and book_slot.end_time >= slot.end_time:
                return False
            if slot.start_time <= book_slot.start_time and slot.end_time >= book_slot.end_time:
                return False
        return True
    
    def book(self, slot: BookSlot) -> bool:
        if self.is_available(slot):
            self.book_slots[slot.date].append(slot)
            return True
        return False


@dataclass
class Booking:
    hotel : Hotel
    user : User
    slot : BookSlot
    id : str = field(default_factory=lambda: str(uuid.uuid4()))

class BookingSystem:
    def __init__(self):
        self.hotels : Dict[str, Hotel] = defaultdict()
        self.users : Dict[str, User] = defaultdict()
        self.bookings : List[Booking] = []
        self._lock = threading.Lock()
    
    def register_user(self, user: User):
        self.users[user.id] = user

    def register_hotel(self, hotel: Hotel):
        self.hotels[hotel.id] = hotel

    def getAllHotels(self, slot : BookSlot) -> List[str]:
        with self._lock:
            available_hotels = []
            for hotel in self.hotels.values():
                if hotel.is_available(slot):
                    available_hotels.append(hotel.id)
            return available_hotels

    def bookHotel(self, user : User, hotel_id : str, slot : BookSlot) -> str:
        with self._lock:
            hotel : Optional[Hotel] = self.hotels.get(hotel_id, None)
            if not hotel or hotel.is_available(slot):
                print(f"hotel with id:{hotel_id} is not available for booking in given slot")
            
            confirm = hotel.book(slot)
            if not confirm:
                print(f"hotel with id:{hotel_id} is not available for booking in given slot")
            
            booking = Booking(hotel, user, slot)
            self.bookings.append(booking)
            return booking.id


if __name__ == "__main__":
    user1 = User(name="Sachin", email="sachin@example.com")
    user2 = User(name="A", email="A@example.com")
    user3 = User(name="B", email="B@example.com")

    bookingSystem = BookingSystem()
    bookingSystem.register_user(user1)
    bookingSystem.register_user(user2)
    bookingSystem.register_user(user3)

    hotel1 = Hotel(name="hotel1", address="add1")
    hotel2 = Hotel(name="hotel2", address="add2")
    hotel3 = Hotel(name="hotel3", address="add3")

    bookingSystem.register_hotel(hotel1)
    bookingSystem.register_hotel(hotel2)
    bookingSystem.register_hotel(hotel3)

    slot1 = BookSlot(1, 1, 2)
    hotels = bookingSystem.getAllHotels(slot1)
    print(hotels)

    bookingSystem.bookHotel(user1, hotels[0], slot1)
    print(bookingSystem.bookings)

    bookingSystem.bookHotel(user2, hotels[0], slot1)

    

            