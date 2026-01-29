
from abc import ABC, abstractmethod


class Transport(ABC):
    @abstractmethod
    def deliver(self):
        pass


class Truck(Transport):
    def deliver(self):
        return "Delivering by land in a box"

class Ship(Transport):
    def deliver(self):
        return "Delivering by sea in a container"

# Creator (The factory)
class Logistics(ABC):
    @abstractmethod
    def create_transport(self) -> Transport:
        pass

    def plan_delivery(self):
        transport = self.create_transport()
        return transport.deliver()

# concrete creator
class RoadLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Truck()

class SeaLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Ship()

# usage (inherently threadsafe as no state is shared)
def client_code(creator : Logistics):
    print(f"client: {creator.plan_delivery()}")

client_code(RoadLogistics())
client_code(SeaLogistics())



'''
2. Factory Method Pattern
Concept: Defines an interface for creating an object but lets subclasses alter the type of objects that will be created. It relies on inheritance.
Use Case: A logistics app (Truck vs. Ship), handling different file formats (PDF vs. Word) where the common processing logic is the same, but the creation differs.

Thread Safety: Factory methods are usually stateless. If the factory merely returns a new instance and holds no internal variables, it is inherently thread-safe.
'''