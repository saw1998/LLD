# Direction
- UP
- DOWN

# ElevatorState
- MOVING
- STOP

# Elevator
- number
- direction : Direction
- lastSeenFloor
- stopAtFloors : list[int]

# ElevatorCallStrategy
- callElevator(atFloor, direction, elevators) -> 
    add atFloor to stopAtFloors of one of the elevator

# Building
- Elevators
- callElevator(atFloor, forDirection) -> Elevator
- floorCount






############################################

Building  1 -- *   Elevator 




# ai result
┌─────────────────────────────────────────────────────────────────┐
│                     SYSTEM ARCHITECTURE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────────┐         ┌─────────────────────┐       │
│   │    Request          │         │    Enums            │       │
│   ├─────────────────────┤         ├─────────────────────┤       │
│   │ - floor             │         │ ElevatorState       │       │
│   │ - direction         │         │ Direction           │       │
│   │ - request_type      │         │ RequestType         │       │
│   │ - timestamp         │         └─────────────────────┘       │
│   └─────────────────────┘                                        │
│              │                                                   │
│              ▼                                                   │
│   ┌──────────────────────────────────────────────────────┐      │
│   │              ElevatorController                       │      │
│   ├──────────────────────────────────────────────────────┤      │
│   │ - elevators: List[Elevator]                          │      │
│   │ - pending_requests: List[Request]                    │      │
│   ├──────────────────────────────────────────────────────┤      │
│   │ + request_elevator(floor, direction) → Elevator      │      │
│   │ + request_floor(elevator_id, floor) → bool           │      │
│   │ + _select_optimal_elevator() → Elevator  [NCD Algo]  │      │
│   │ + trigger_building_emergency()                       │      │
│   │ + step() → simulate one tick                         │      │
│   └──────────────────────────────────────────────────────┘      │
│              │                                                   │
│              │ manages 1..*                                      │
│              ▼                                                   │
│   ┌──────────────────────────────────────────────────────┐      │
│   │                    Elevator                           │      │
│   ├──────────────────────────────────────────────────────┤      │
│   │ - current_floor: int                                 │      │
│   │ - state: ElevatorState                               │      │
│   │ - direction: Direction                               │      │
│   │ - up_requests: Set[int]     [SCAN Algorithm]         │      │
│   │ - down_requests: Set[int]                            │      │
│   ├──────────────────────────────────────────────────────┤      │
│   │ + add_request(floor) → bool                          │      │
│   │ + move() → process one step                          │      │
│   │ + trigger_emergency()                                │      │
│   │ + is_available() → bool                              │      │
│   └──────────────────────────────────────────────────────┘      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘