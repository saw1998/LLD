'''
2. Observer Pattern (The "Pub/Sub" Pattern)
Concept: Defines a one-to-many dependency so that when one object changes state, all its dependents are notified and updated automatically.
Use Case: Event handling systems, Newsletter subscriptions, MVC Architecture (Model updates View).

Thread Safety: The list of observers is a shared resource. If one thread adds an observer while another is notifying, Python throws a RuntimeError (dictionary/list changed size during iteration). You must lock the list.
'''

from abc import ABC, abstractmethod
import threading


class Observer(ABC):
    @abstractmethod
    def update(self, message):
        pass

class NewsAgency:
    def __init__(self):
        self._observers = []
        self._lock = threading.Lock()

    def attach(self, observer: Observer):
        with self._lock:
            self._observers.append(observer)
    
    def detach(self, observer: Observer):
        with self._lock:
            self._observers.remove(observer)
    
    def notify(self, message):
        with self._lock:
            for observer in self._observers:
                observer.update(message)


class PhoneApp(Observer):
    def update(self, message):
        print(f"Phone notification : {message}")

class EmailServer(Observer):
    def update(self, message):
        print(f"Sending email: {message}")


agency = NewsAgency()
app = PhoneApp()
email = EmailServer()

agency.attach(app)
agency.attach(email)

agency.notify("Breaking news!!")
