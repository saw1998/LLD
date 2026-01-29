# Booking
- user
- hotel
- bookSlot

# User
- id
- name
- email


# BookSlots
- date
- startTime
- endTime


# Hotel
- id
- name
- address
- availability : dict[date, list[BookSlots]]


# HotelBookingSystem
- Hotels : list[Hotel]
- Users : list[User]
- getAllHotels(date, BookSlot) -> list[Hotel]
- bookHotel(user, hotel) -> Booking
