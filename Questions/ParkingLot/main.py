from enum import Enum
from datetime import datetime
from typing import Optional, Dict, List


# ==================== ENUMS ====================
# Start with enums - they're quick and set the foundation

class VehicleType(Enum):
    """Different vehicle types supported"""
    BIKE = 1
    CAR = 2
    TRUCK = 3


class SpotSize(Enum):
    """
    Spot sizes with numeric values for easy comparison.
    Higher value = larger spot
    """
    SMALL = 1    # Fits bikes only
    MEDIUM = 2   # Fits bikes & cars
    LARGE = 3    # Fits all vehicles


# ==================== VEHICLE CLASSES ====================
# Using inheritance: Base Vehicle class + specific vehicle types

class Vehicle:
    """
    Base class for all vehicles.
    
    Edge Cases to Consider:
    - Empty/None license plate -> validate in constructor
    - Duplicate license plates -> handled at ParkingLot level
    """
    
    # Class-level mapping: which vehicle needs which minimum spot size
    SPOT_REQUIREMENTS = {
        VehicleType.BIKE: SpotSize.SMALL,
        VehicleType.CAR: SpotSize.MEDIUM,
        VehicleType.TRUCK: SpotSize.LARGE,
    }
    
    def __init__(self, license_plate: str, vehicle_type: VehicleType):
        if not license_plate or not license_plate.strip():
            raise ValueError("License plate cannot be empty")
        self.license_plate = license_plate.strip().upper()
        self.vehicle_type = vehicle_type
    
    def get_required_spot_size(self) -> SpotSize:
        """Returns minimum spot size needed for this vehicle"""
        return self.SPOT_REQUIREMENTS[self.vehicle_type]


# Concrete vehicle classes - simple inheritance
class Bike(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.BIKE)


class Car(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.CAR)


class Truck(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.TRUCK)


# ==================== PARKING SPOT ====================

class ParkingSpot:
    """
    Represents a single parking spot.
    
    Composition: A spot HAS a vehicle (when occupied)
    
    Edge Cases:
    - Trying to park in occupied spot
    - Vehicle too large for spot
    - Removing vehicle from empty spot
    """
    
    def __init__(self, spot_id: str, size: SpotSize, floor_number: int):
        self.spot_id = spot_id
        self.size = size
        self.floor_number = floor_number
        self.vehicle: Optional[Vehicle] = None  # Composition
    
    def is_available(self) -> bool:
        """Check if spot is free"""
        return self.vehicle is None
    
    def can_fit(self, vehicle: Vehicle) -> bool:
        """
        Check if vehicle can physically fit.
        Rule: Spot size must be >= vehicle's required size
        e.g., Car can park in MEDIUM or LARGE, but not SMALL
        """
        required = vehicle.get_required_spot_size()
        return self.size.value >= required.value
    
    def park(self, vehicle: Vehicle) -> bool:
        """
        Attempt to park a vehicle.
        Returns True if successful, False otherwise.
        """
        # Edge case: spot already occupied
        if not self.is_available():
            return False
        # Edge case: vehicle doesn't fit
        if not self.can_fit(vehicle):
            return False
        
        self.vehicle = vehicle
        return True
    
    def remove_vehicle(self) -> Optional[Vehicle]:
        """Remove and return the parked vehicle (if any)"""
        vehicle = self.vehicle
        self.vehicle = None
        return vehicle


# ==================== TICKET (Entry/Exit Tracking) ====================

class Ticket:
    """
    Parking ticket - tracks entry/exit times.
    
    Composition: Ticket HAS a vehicle reference and spot reference
    
    Edge Cases:
    - Getting duration before exit (use current time)
    - Very short durations (minimum charge)
    """
    
    def __init__(self, ticket_id: str, vehicle: Vehicle, spot: ParkingSpot):
        self.ticket_id = ticket_id
        self.vehicle = vehicle
        self.spot = spot
        self.entry_time: datetime = datetime.now()
        self.exit_time: Optional[datetime] = None
        self.is_paid: bool = False
    
    def set_exit_time(self):
        """Mark the exit time"""
        self.exit_time = datetime.now()
    
    def get_duration_hours(self) -> float:
        """
        Calculate parking duration in hours.
        If not exited yet, calculates from entry to now.
        """
        end_time = self.exit_time if self.exit_time else datetime.now()
        duration = end_time - self.entry_time
        return duration.total_seconds() / 3600


# ==================== PAYMENT CALCULATOR ====================

class PaymentCalculator:
    """
    Handles payment calculation logic.
    
    Strategy: Different rates per vehicle type
    
    Edge Cases:
    - Duration less than 1 hour -> charge minimum 1 hour
    - Fractional hours -> round UP (ceiling)
    """
    
    # Hourly rates (can be configured)
    HOURLY_RATES = {
        VehicleType.BIKE: 10,
        VehicleType.CAR: 20,
        VehicleType.TRUCK: 30,
    }
    
    MINIMUM_HOURS = 1  # Minimum charge
    
    @classmethod
    def calculate_fee(cls, ticket: Ticket) -> float:
        """Calculate total parking fee"""
        hours = ticket.get_duration_hours()
        
        # Round UP to nearest hour, minimum 1 hour
        import math
        billable_hours = max(cls.MINIMUM_HOURS, math.ceil(hours))
        
        rate = cls.HOURLY_RATES.get(ticket.vehicle.vehicle_type, 20)
        return billable_hours * rate


# ==================== FLOOR ====================

class Floor:
    """
    Represents a parking floor with multiple spots.
    
    Composition: Floor HAS multiple ParkingSpots
    """
    
    def __init__(self, floor_number: int):
        self.floor_number = floor_number
        self.spots: Dict[str, ParkingSpot] = {}  # spot_id -> ParkingSpot
    
    def add_spot(self, spot: ParkingSpot):
        """Add a parking spot to this floor"""
        self.spots[spot.spot_id] = spot
    
    def find_available_spot(self, vehicle: Vehicle) -> Optional[ParkingSpot]:
        """
        Find first available spot that can fit the vehicle.
        
        Optimization: Could prioritize exact-fit spots first
        (e.g., park bike in SMALL before MEDIUM)
        """
        required_size = vehicle.get_required_spot_size()
        
        # First try to find exact-fit spot (optimal space usage)
        for spot in self.spots.values():
            if spot.is_available() and spot.size == required_size:
                return spot
        
        # Then try any spot that fits
        for spot in self.spots.values():
            if spot.is_available() and spot.can_fit(vehicle):
                return spot
        
        return None
    
    def get_available_count(self) -> Dict[SpotSize, int]:
        """Get count of available spots by size"""
        counts = {size: 0 for size in SpotSize}
        for spot in self.spots.values():
            if spot.is_available():
                counts[spot.size] += 1
        return counts


# ==================== PARKING LOT (Main Class) ====================

class ParkingLot:
    """
    Main class - manages entire parking lot.
    
    Composition: ParkingLot HAS multiple Floors
    
    Key Responsibilities:
    - Entry: Find spot, create ticket
    - Exit: Calculate payment, free spot
    - Track all active tickets
    
    Edge Cases Handled:
    - Vehicle already parked (duplicate entry)
    - No available spots (lot full)
    - Invalid ticket on exit
    - Vehicle not found
    """
    
    def __init__(self, name: str):
        self.name = name
        self.floors: List[Floor] = []
        
        # Tracking structures
        self.active_tickets: Dict[str, Ticket] = {}       # ticket_id -> Ticket
        self.vehicle_ticket_map: Dict[str, str] = {}      # license_plate -> ticket_id
        
        # Ticket ID generation
        self._ticket_counter = 0
    
    def add_floor(self, floor: Floor):
        """Add a floor to the parking lot"""
        self.floors.append(floor)
    
    def _generate_ticket_id(self) -> str:
        """Generate unique ticket ID"""
        self._ticket_counter += 1
        return f"TKT-{self._ticket_counter:06d}"
    
    # -------- ENTRY --------
    def park_vehicle(self, vehicle: Vehicle) -> Optional[Ticket]:
        """
        Main entry point: Park a vehicle.
        
        Returns: Ticket if successful, None if failed
        """
        # Edge case: Vehicle already parked
        if vehicle.license_plate in self.vehicle_ticket_map:
            print(f"Error: Vehicle {vehicle.license_plate} already parked!")
            return None
        
        # Edge case: No floors configured
        if not self.floors:
            print("Error: No floors in parking lot!")
            return None
        
        # Find available spot across all floors
        for floor in self.floors:
            spot = floor.find_available_spot(vehicle)
            if spot:
                # Park the vehicle
                if spot.park(vehicle):
                    # Create and track ticket
                    ticket = Ticket(
                        self._generate_ticket_id(),
                        vehicle,
                        spot
                    )
                    self.active_tickets[ticket.ticket_id] = ticket
                    self.vehicle_ticket_map[vehicle.license_plate] = ticket.ticket_id
                    
                    print(f"✓ Parked {vehicle.license_plate} at "
                          f"Floor {floor.floor_number}, Spot {spot.spot_id}")
                    return ticket
        
        # Edge case: No available spots
        print(f"Error: No available spots for {vehicle.vehicle_type.name}!")
        return None
    
    # -------- EXIT --------
    def exit_vehicle(self, ticket_id: str) -> Optional[float]:
        """
        Main exit point: Process payment and remove vehicle.
        
        Returns: Fee amount if successful, None if failed
        """
        # Edge case: Invalid/unknown ticket
        if ticket_id not in self.active_tickets:
            print(f"Error: Invalid ticket {ticket_id}!")
            return None
        
        ticket = self.active_tickets[ticket_id]
        
        # Set exit time and calculate fee
        ticket.set_exit_time()
        fee = PaymentCalculator.calculate_fee(ticket)
        
        # Free up the spot
        ticket.spot.remove_vehicle()
        ticket.is_paid = True
        
        # Clean up tracking
        del self.vehicle_ticket_map[ticket.vehicle.license_plate]
        del self.active_tickets[ticket_id]
        
        print(f"✓ Vehicle {ticket.vehicle.license_plate} exited. "
              f"Duration: {ticket.get_duration_hours():.2f}h, Fee: ${fee:.2f}")
        return fee
    
    # -------- UTILITY METHODS --------
    def get_availability(self) -> Dict[int, Dict[SpotSize, int]]:
        """Get available spots per floor"""
        return {
            floor.floor_number: floor.get_available_count()
            for floor in self.floors
        }
    
    def is_full(self, vehicle_type: VehicleType = None) -> bool:
        """Check if parking lot is full (optionally for specific vehicle type)"""
        for floor in self.floors:
            for spot in floor.spots.values():
                if spot.is_available():
                    if vehicle_type is None:
                        return False
                    # Check if this spot can fit the vehicle type
                    temp_vehicle = Vehicle("TEMP", vehicle_type)
                    if spot.can_fit(temp_vehicle):
                        return False
        return True


# ==================== FACTORY/HELPER ====================

def create_parking_lot(
    name: str,
    floors: int,
    small_per_floor: int,
    medium_per_floor: int,
    large_per_floor: int
) -> ParkingLot:
    """Factory function to create a configured parking lot"""
    lot = ParkingLot(name)
    
    for floor_num in range(1, floors + 1):
        floor = Floor(floor_num)
        spot_counter = 1
        
        # Add small spots
        for _ in range(small_per_floor):
            floor.add_spot(ParkingSpot(
                f"F{floor_num}-S{spot_counter}",
                SpotSize.SMALL,
                floor_num
            ))
            spot_counter += 1
        
        # Add medium spots
        for _ in range(medium_per_floor):
            floor.add_spot(ParkingSpot(
                f"F{floor_num}-M{spot_counter}",
                SpotSize.MEDIUM,
                floor_num
            ))
            spot_counter += 1
        
        # Add large spots
        for _ in range(large_per_floor):
            floor.add_spot(ParkingSpot(
                f"F{floor_num}-L{spot_counter}",
                SpotSize.LARGE,
                floor_num
            ))
            spot_counter += 1
        
        lot.add_floor(floor)
    
    return lot


# ==================== DEMO / TESTING ====================

if __name__ == "__main__":
    # Create parking lot: 2 floors, 5 small, 10 medium, 3 large spots each
    lot = create_parking_lot("City Center Parking", 2, 5, 10, 3)
    
    print("=" * 50)
    print("PARKING LOT DEMO")
    print("=" * 50)
    
    # Test parking different vehicles
    car1 = Car("ABC-1234")
    car2 = Car("XYZ-9999")
    bike1 = Bike("BIKE-001")
    truck1 = Truck("TRUCK-01")
    
    # Park vehicles
    t1 = lot.park_vehicle(car1)
    t2 = lot.park_vehicle(bike1)
    t3 = lot.park_vehicle(truck1)
    
    # Edge case: Try parking same vehicle again
    t_dup = lot.park_vehicle(car1)  # Should fail
    
    print(f"\nAvailability: {lot.get_availability()}")
    
    # Exit vehicles
    print("\n--- Exits ---")
    if t1:
        lot.exit_vehicle(t1.ticket_id)
    
    # Edge case: Invalid ticket
    lot.exit_vehicle("INVALID-TICKET")
    
    print(f"\nFinal Availability: {lot.get_availability()}")