
from collections.abc import Set
from dataclasses import dataclass
from enum import Enum
import threading
import time
from typing import Optional


class ElevatorState(Enum):
    IDLE = "idle"
    MOVING_UP = "moving_up"
    MOVING_DOWN = "moving_down"
    DOOR_OPEN = "door_open"
    MAINTENANCE = "maintenance"
    EMERGENCY = "emergency"

class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0


class RequestType(Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"

# request class
@dataclass
class Request:
    floor : int
    direction : Optional[Direction] = None
    request_type : RequestType = RequestType.EXTERNAL
    timestamp : Optional[float] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

    def __hash__(self):
        return hash((self.floor, self.direction, self.request_type))

    def __eq__(self, other):
        if not isinstance(other, Request):
            return False
        return (self.floor == other.floor and
                self.direction == other.direction and
                self.request_type == other.request_type
                )

# elecator class
class Elevator:
    """
    Single elevator with state management.
    
    Uses SCAN/LOOK Algorithm:
    - Continue in current direction
    - Serve all requests in that direction
    - Reverse when no more requests ahead
    
    Edge Cases:
    - At top/bottom floor -> must reverse
    - Emergency -> stop immediately, ignore requests
    - Request for current floor -> open doors immediately
    """

    def __init__(self, elevator_id : int, min_floor: int = 0, max_floor: int = 10 ):
        self.id = elevator_id
        self.current_floor : int = 0
        self.state: ElevatorState = ElevatorState.IDLE
        self.direction : Direction = Direction.IDLE

        # floor boundries
        self.min_floor = min_floor
        self.max_floor = max_floor

        # request tracking set for O(1) lookup
        # separate queue for up/down direction (scan algorithm)
        self.up_requests : set[int] = set()
        self.down_requests : set[int] = set()

        # capacity tracking
        self.max_capacity : int = 10
        self.current_load : int  = 0

        # thread safety
        self._lock = threading.Lock()

    # request handling
    def add_request(self, floor: int, direction: Optional[Direction] = None) -> bool:
        '''
        Add a floor request to appropiate queue

        logic:
        - if elevator is idle, direction is based on request position
        - if moving, add to appropiate direction queue

        returns: True if request accepted
        '''

        with self._lock:
            if not self._is_valid_floor(floor):
                print(f"Elevator {self.id}: Invalid floor {floor}")
                return False

            # edge case: emergency
            if self.state == ElevatorState.EMERGENCY:
                print(f"Elevator {self.id}: In emergency, cannot accept request")
                return False

            # at capacity
            if self.current_load >= self.max_capacity:
                print(f"Elevator {self.id} is at full capacity")
                return False

            # already at requested floor
            if self.current_floor == floor and self.state == ElevatorState.IDLE:
                self._open_doors()
                return True

            if floor > self.current_floor:
                self.up_requests.add(floor)
            elif floor < self.current_floor:
                self.down_requests.add(floor)

            # update state if idle
            if self.state == ElevatorState.IDLE:
                self._set_direction_for_request(floor)

            print(f"Elevator {self.id} : added floor {floor} to queue")
            return True

    def _is_valid_floor(self, floor: int) -> bool:
        return floor >= self.min_floor and floor <= self.max_floor

    def _open_doors(self):
        self.state = ElevatorState.DOOR_OPEN
        print(f"Elevator {self.id}: Doors open at floor {self.current_floor}")

        self._close_doors()

    def _close_doors(self):
        if self.state == ElevatorState.DOOR_OPEN:
            if self.up_requests or self.down_requests:
                if self.direction == Direction.UP:
                    self.state = ElevatorState.MOVING_UP
                else:
                    self.state = ElevatorState.MOVING_DOWN
            else:
                self.state = ElevatorState.IDLE
                self.direction = Direction.IDLE
            print(f"Elevator {self.id}: Doors closed")
    
    def _set_direction_request(self, floor: int):
        if floor > self.current_floor:
            self.direction = Direction.UP
            self.state = ElevatorState.MOVING_UP
        elif floor < self.current_floor:
            self.direction = Direction.DOWN
            self.state = ElevatorState.MOVING_DOWN

    # movement (scan algorithm)
    def move(self):
        '''
        Move elevator one floor in current direction
        called by controllers main loop

        scan/look algo
        1. continue in current direction
        2. stop if current floor is in request set
        3. reverse direction when no more requests ahead
        '''

        with self._lock:
            if self.state in [ElevatorState.EMERGENCY, 
                              ElevatorState.MAINTENANCE,
                              ElevatorState.DOOR_OPEN
                              ]:
                return
            
            # no reqeust
            if not self.up_requests and not self.down_requests:
                self.state = ElevatorState.IDLE
                self.direction = Direction.IDLE
                return

            if self.direction == Direction.UP:
                self._move_up()
            elif self.direction == Direction.DOWN:
                self._move_down()
            else:
                # was idle pick a direction
                self._pick_direction()
            
            self._check_stop()
    
    def _move_up(self):
        if self.current_floor < self.max_floor:
            self.current_floor += 1
            self.state = ElevatorState.MOVING_UP
            print(f"Elevator {self.id} moved to floor {self.current_floor}")
        else:
            self._reversed_direction()
    
    def _move_down(self)