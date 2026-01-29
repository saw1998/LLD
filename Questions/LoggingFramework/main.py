
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
import threading
import time

from singleton_base import SingletonBase


class LogLevel(IntEnum):
    DEBUG = 10
    INFO = 20
    WARN = 30
    ERROR = 40

@dataclass
class LogRecord:
    level : LogLevel
    message : str
    timestamp : float

class Formatter(ABC):
    @abstractmethod
    def format(self, record: LogRecord) -> str:
        pass

class SimpleFormatter(Formatter):
    def format(self, record: LogRecord) -> str:
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(record.timestamp))
        return f"[{ts}] [{record.level.name}] {record.message}"

class Handler:
    def __init__(self, formatter: Formatter):
        self.formatter = formatter
        self.lock = threading.Lock()

    def emit(self, record: LogRecord):
        raise NotImplementedError
    
class ConsoleHandler(Handler):
    def emit(self, record: LogRecord):
        with self.lock:
            print(self.formatter.format(record))

class FileHandler(Handler):
    def __init__(self, file_path :str, formatter : Formatter):
        super().__init__(formatter)
        self.file_path = file_path

    def emit(self, record: LogRecord):
        with self.lock:
            with open(self.file_path, "a") as f:
                f.write(self.formatter.format(record) + "\n")


class Logger(SingletonBase):
    def __init__(self):
        self.level = LogLevel.INFO
        self.handlers = []

    def set_level(self, level : LogLevel):
        self.level = level
    
    def add_handler(self, handler:Handler):
        self.handlers.append(handler)
    
    def log(self, level: LogLevel, message: str):
        if level < self.level:
            return
        
        record = LogRecord(
            level = level,
            message=message,
            timestamp=time.time()
        )

        for handler in self.handlers:
            handler.emit(record)

    def debug(self, msg: str):
        self.log(LogLevel.DEBUG, msg)

    def info(self, msg: str):
        self.log(LogLevel.INFO, msg)

    def warn(self, msg: str):
        self.log(LogLevel.WARN, msg)

    def error(self, msg: str):
        self.log(LogLevel.ERROR, msg)

if __name__ == "__main__":
    logger = Logger()

    formatter = SimpleFormatter()
    logger.add_handler(ConsoleHandler(formatter))
    logger.add_handler(FileHandler("app.log", formatter))

    logger.set_level(LogLevel.DEBUG)

    logger.info("Application started")
    logger.error("Something went wrong")