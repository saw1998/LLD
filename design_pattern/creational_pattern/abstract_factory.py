
from abc import ABC, abstractmethod
import threading


class Button(ABC):
    @abstractmethod
    def paint(self):
        pass

class Checkbox(ABC):
    @abstractmethod
    def paint(self):
        pass

# concrete class
class WinButton(Button):
    def paint(self):
        return "Render a button in window style"

class MacButton(Button):
    def paint(self):
        return "Render a button in macOS style"

class WinCheckbox(Checkbox):
    def paint(self):
        return "Render a checkbox in window style"

class MacCheckbox(Checkbox):
    def paint(self):
        return "Render a checkbox in macOs style"

class GUIFactory(ABC):
    @abstractmethod
    def create_button(self) -> Button:
        pass

    @abstractmethod
    def create_checkbox(self) -> Checkbox:
        pass

# concrete factories (threadsafe with state)
class WinFactory(GUIFactory):
    def __init__(self):
        self._count = 0
        self._lock = threading.Lock()
    
    def create_button(self) -> Button:
        with self._lock:
            self._count += 1
        return WinButton()

    def create_checkbox(self) -> Checkbox:
        return WinCheckbox()

class MacFactory(GUIFactory):
    def create_button(self) -> Button:
        return MacButton()
    
    def create_checkbox(self) -> Checkbox:
        return MacCheckbox()

def create_ui(factory: GUIFactory):
    btn = factory.create_button()
    chk = factory.create_checkbox()
    print(btn.paint())
    print(chk.paint())


create_ui(MacFactory())
create_ui(WinFactory())

'''
3. Abstract Factory Pattern
Concept: Allows you to produce families of related objects without specifying their concrete classes. It’s a "Factory of Factories."
Use Case: UI Libraries (Creating a button AND a checkbox for Windows vs. macOS).

Thread Safety: Like the Factory Method, Abstract Factories are typically stateless containers for creation logic. If they do need to maintain a shared state (e.g., counting how many widgets were created globally), you must add locks.
'''

