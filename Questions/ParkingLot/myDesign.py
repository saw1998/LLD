
from abc import ABC, abstractmethod
from enum import Enum
import random
import time
from typing import Dict, Optional
import uuid

# needs to be in increasing order by size
class VehicleType(Enum):
    BIKE = 1
    CAR = 2
    TRUCK = 3

class Vehicle(ABC):
    def __init__(self, number_plate: str, vehicleType : VehicleType):
        self.number_plate = number_plate
        self.vehicleType = vehicleType

class Truck(Vehicle):
    def __init__(self, number_plate):
        super().__init__(number_plate, VehicleType.TRUCK)

class Car(Vehicle):
    def __init__(self, number_plate):
        super().__init__(number_plate, VehicleType.CAR)

class Bike(Vehicle):
    def __init__(self, number_plate):
        super().__init__(number_plate, VehicleType.BIKE)

# needs to be in increasing order by size
class ParkingSpotType(Enum):
    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class ParkingSpot:
    def __init__(self, floor : int, spotType : ParkingSpotType):
        self.id = uuid.uuid4()
        self.floor = floor
        self.free = True
        self.spotType = spotType
    
    def occupy(self):
        self.free = False

class Ticket:
    def __init__(self, parkingSpot : ParkingSpot):
        self.id = uuid.uuid4()
        self.parkingSpot = parkingSpot
        self.enterTime = time.time()

class Payment(ABC):
    @abstractmethod
    def pay(self, amountInRupee : int) -> bool:
        pass

class UPIPayment(Payment):
    def pay(self, amountInRupee: int) -> bool:
        print(f"{amountInRupee} rupee paid using upi")
        return True

class FareCalculator(ABC):
    @abstractmethod
    def getFair(self, forSeconds : float, forSpotType : ParkingSpotType) -> int:
        pass

class FareBySizeAndTime(FareCalculator):
    def __init__(self, farePerSecond : int, fareBySize : Dict[ParkingSpotType, int]):
        self.fairPerSecond = farePerSecond
        self.fairBySize = fareBySize

    def getFair(self, forSeconds: float, forSpotType: ParkingSpotType) -> int:
        parkSecond = int(forSeconds)
        return parkSecond * self.fairPerSecond * self.fairBySize[forSpotType]

class ParkingLot:
    def __init__(self, parkingSpots : list[ParkingSpot], fareStragegy : FareCalculator):
        self.parkingSpots = parkingSpots
        self.fareStrategy = fareStragegy

    def parkVehicle(self, vehicle : Vehicle) -> Optional[Ticket]:
        for parkingSpot in self.parkingSpots:
            if parkingSpot.free and parkingSpot.spotType.value >= vehicle.vehicleType.value:
                parkingSpot.occupy()
                return Ticket(parkingSpot)
        return None

    def unparkVehicle(self, ticket: Ticket, payment : Payment) -> bool:
        currentTime = time.time()
        parkTime = currentTime - ticket.enterTime
        amount = self.fareStrategy.getFair(parkTime, ticket.parkingSpot.spotType)

        payment.pay(amount)
        return True

if __name__ == "__main__":
    parkingSpots : list[ParkingSpot] = []
    for i in range(30):
        spotType = random.choice(list(ParkingSpotType))
        parkingSpots.append(ParkingSpot(i//10, spotType))
    
    fareStrategy = FareBySizeAndTime(2, {ParkingSpotType.SMALL :1, ParkingSpotType.MEDIUM : 2, ParkingSpotType.LARGE : 3 })
    parkingLot = ParkingLot(parkingSpots, fareStrategy)

    myCar = Car("1232423")
    ticket = parkingLot.parkVehicle(myCar)
    
    time.sleep(4)
    if ticket:
        parkingLot.unparkVehicle(ticket, UPIPayment())


