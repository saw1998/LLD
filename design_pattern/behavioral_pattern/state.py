
# State Interface
from abc import ABC, abstractmethod
import threading


class DocumentState(ABC):
    @abstractmethod
    def publish(self): 
        pass

class Draft(DocumentState):
    def publish(self):
        print("Draft moved to moderation.")
        return Moderation()

class Moderation(DocumentState):
    def publish(self):
        print("Moderation approved. Published")
        return Published()

class Published(DocumentState):
    def publish(self):
        print("Already Published. Do nothing...")
        return self

# Context (Thread Safe)
class Document:
    def __init__(self):
        self.state = Draft()
        self._lock = threading.Lock()

    def publish_document(self):
        with self._lock:
            # the state transistion logic happen automically
            self.state = self.state.publish()

# usage
doc = Document()
doc.publish_document() #Moved to moderation
doc.publish_document() #Moved to published
doc.publish_document() # does nothibng

        