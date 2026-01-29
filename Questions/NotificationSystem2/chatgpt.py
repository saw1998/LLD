
from dataclasses import dataclass
from enum import Enum, auto


class ChannelType(Enum):
    EMAIL = auto()
    SMS = auto()
    SLACK = auto()

@dataclass(frozen=True)
class Notification:
    channel: ChannelType
    recipient : str
