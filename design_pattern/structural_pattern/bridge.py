'''
2. Bridge Pattern
Concept: Decouples an abstraction from its implementation so the two can vary independently. It prevents a Cartesian product of classes (e.g., instead of WindowsButton, MacButton, WindowsWindow, MacWindow, you separate OS logic from UIElement logic).
Use Case: A Remote Control (Abstraction) working with different Devices (TV, Radio - Implementations).

Thread Safety: Ensure the Implementation (Device) is protected if multiple Remotes try to change it simultaneously.
'''

from abc import ABC, abstractmethod
from threading import Lock, Thread
import time


# =========================
# Implementation Layer
# =========================

class Device(ABC):
    """
    Implementation interface.
    Concrete devices must be thread-safe.
    """

    def __init__(self):
        self._lock = Lock()

    @abstractmethod
    def power_on(self): pass

    @abstractmethod
    def power_off(self): pass

    @abstractmethod
    def set_volume(self, volume: int): pass

    @abstractmethod
    def get_status(self) -> str: pass


class TV(Device):
    def __init__(self):
        super().__init__()
        self.is_on = False
        self.volume = 10

    def power_on(self):
        with self._lock:
            self.is_on = True
            print("TV → ON")

    def power_off(self):
        with self._lock:
            self.is_on = False
            print("TV → OFF")

    def set_volume(self, volume: int):
        with self._lock:
            self.volume = max(0, min(100, volume))
            print(f"TV → Volume {self.volume}")

    def get_status(self) -> str:
        with self._lock:
            return f"TV(status={'ON' if self.is_on else 'OFF'}, volume={self.volume})"


class Radio(Device):
    def __init__(self):
        super().__init__()
        self.is_on = False
        self.volume = 5

    def power_on(self):
        with self._lock:
            self.is_on = True
            print("Radio → ON")

    def power_off(self):
        with self._lock:
            self.is_on = False
            print("Radio → OFF")

    def set_volume(self, volume: int):
        with self._lock:
            self.volume = max(0, min(20, volume))
            print(f"Radio → Volume {self.volume}")

    def get_status(self) -> str:
        with self._lock:
            return f"Radio(status={'ON' if self.is_on else 'OFF'}, volume={self.volume})"


# =========================
# Abstraction Layer
# =========================

class Remote:
    """
    Abstraction.
    Works with ANY Device.
    """

    def __init__(self, device: Device):
        self._device = device

    def toggle_power(self):
        if "ON" in self._device.get_status():
            self._device.power_off()
        else:
            self._device.power_on()

    def volume_up(self):
        self._device.set_volume(self._current_volume() + 1)

    def volume_down(self):
        self._device.set_volume(self._current_volume() - 1)

    def _current_volume(self) -> int:
        status = self._device.get_status()
        return int(status.split("volume=")[1].rstrip(")"))


class AdvancedRemote(Remote):
    """
    Refined Abstraction.
    Adds new behavior without touching Device code.
    """

    def mute(self):
        print("Remote → MUTE")
        self._device.set_volume(0)


# =========================
# Demo: Thread Safety
# =========================

def remote_task(remote: Remote):
    remote.toggle_power()
    remote.volume_up()
    time.sleep(0.1)
    remote.volume_up()


if __name__ == "__main__":
    tv = TV()

    remote1 = Remote(tv)
    remote2 = AdvancedRemote(tv)

    t1 = Thread(target=remote_task, args=(remote1,))
    t2 = Thread(target=remote_task, args=(remote2,))

    t1.start()
    t2.start()

    t1.join()
    t2.join()

    print("\nFinal Device State:")
    print(tv.get_status())


'''
❌ The Original Problem (Without Bridge)

If you tightly coupled remotes and devices:

TVRemote
AdvancedTVRemote
RadioRemote
AdvancedRadioRemote


Adding:

a new device → multiply remotes

a new remote type → multiply devices

This is the Cartesian explosion problem.
'''
