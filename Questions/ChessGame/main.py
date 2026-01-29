
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple


class Color(Enum):
    WHITE = "white"
    BLACK = "black"

class GameState(Enum):
    ACTIVE = "active"
    CHECK = "check"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    RESIGNED = "resigned"

# position
@dataclass(frozen = True)
class Position:
    row: int
    col : int

    def is_valid(self) -> bool:
        return 0 <= self.row < 8 and 0 <= self.col < 8
    
    # def __add__(self, other: Tuple[int, int])

class Piece(ABC):
    def __init__(self, color: Color, position: Position):
        self.color = color
        self.position = position
        self.has_moved = False

    @property
    @abstractmethod
    def symbol(self) -> str:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        '''Piece name'''
        pass

    @abstractmethod
    def get_valid_moves(self, board: 'Board') -> List[Position]:
        pass

    def _get_moves_in_direction(self, board: 'Board',
                                direction : List[Tuple[int, int]],
                                single_step : bool = False
                                ) -> List[Position]:
        moves = []

        for d_row, d_col in direction:
            current = self.position

            while True:
                current = current + (d_row, d_col)

                # off board
                if not current.is_valid():
                    break

                
