# Position
- x_pos
- y_pos

# Piece (interface)
 - color
 - position
 - getAllMoves() -> list[Position]
 - moveTo(position) <check first if this pos is posible>
 
# Ghoda(Piece)
# Hathi(Piece)
# Camel(Piece)
...

Color (Enum)

# Player
- Color
- pieces : list[Piece]

# Board
 - WhitePlayer : Player
 - BlackPlayer : Player

 isWhitePlayerTurn : bool


<!-- ai -->
┌──────────────────────────────────────────────────────────────────┐
│                      POLYMORPHISM STRUCTURE                       │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│                    ┌─────────────────┐                           │
│                    │  Piece (ABC)    │                           │
│                    ├─────────────────┤                           │
│                    │ - color         │                           │
│                    │ - position      │                           │
│                    │ - has_moved     │                           │
│                    ├─────────────────┤                           │
│                    │ + get_valid_moves() → abstract              │
│                    │ + _get_moves_in_direction()                 │
│                    └────────┬────────┘                           │
│                             │                                     │
│         ┌───────┬───────┬───┴───┬───────┬───────┐               │
│         ▼       ▼       ▼       ▼       ▼       ▼               │
│      ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌──────┐ ┌─────┐          │
│      │King │ │Queen│ │Rook │ │Bish.│ │Knight│ │Pawn │          │
│      └─────┘ └─────┘ └─────┘ └─────┘ └──────┘ └─────┘          │
│         │       │       │       │       │       │               │
│         └───────┴───────┴───┬───┴───────┴───────┘               │
│                  Each overrides get_valid_moves()                 │
│                                                                   │
├──────────────────────────────────────────────────────────────────┤
│                      COMPOSITION STRUCTURE                        │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│   ┌─────────────────────────────────────────────────────────┐    │
│   │                    ChessGame                             │    │
│   ├─────────────────────────────────────────────────────────┤    │
│   │ - board: Board                                          │    │
│   │ - current_turn: Color                                   │    │
│   │ - state: GameState                                      │    │
│   ├─────────────────────────────────────────────────────────┤    │
│   │ + make_move(from, to) → bool                            │    │
│   │ + is_in_check(color) → bool                             │    │
│   │ + is_checkmate(color) → bool                            │    │
│   │ + _is_move_legal(from, to) → bool                       │    │
│   └───────────────────────┬─────────────────────────────────┘    │
│                           │ has-a                                 │
│                           ▼                                       │
│   ┌─────────────────────────────────────────────────────────┐    │
│   │                      Board                               │    │
│   ├─────────────────────────────────────────────────────────┤    │
│   │ - grid: 8x8 List[List[Piece]]                           │    │
│   │ - kings: Dict[Color, King]                              │    │
│   ├─────────────────────────────────────────────────────────┤    │
│   │ + place_piece() / remove_piece() / move_piece()         │    │
│   │ + get_piece_at(position) → Piece                        │    │
│   │ + get_all_pieces(color) → List[Piece]                   │    │
│   │ + copy() → Board  (for simulation)                      │    │
│   └─────────────────────────────────────────────────────────┘    │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘