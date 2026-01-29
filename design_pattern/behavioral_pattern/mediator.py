'''
7. Mediator Pattern
Concept: Reduces chaotic dependencies between objects. Instead of Object A talking to B, C, and D directly, they all talk to a Mediator object.
Use Case: Air Traffic Control (Planes don't talk to each other, they talk to the tower), Chat Room.

Thread Safety: The Mediator is a bottleneck. It must handle concurrent messages from multiple "Colleagues" (objects) safely using locks or queues.
'''

import threading


class ChatRoomMediator:
    def __init__(self):
        self._lock = threading.Lock()

    def show_message(self, user, message) : 
        with self._lock:
            print(f"[{user.name}] : {message}")


class User:
    def __init__(self, name, mediator : ChatRoomMediator):
        self.name = name
        self.mediator = mediator

    def send(self, message):
        self.mediator.show_message(self, message)

    
meidator = ChatRoomMediator()
u1 = User("Alice", meidator)
u2 = User("Bob", meidator)

# even if threads run these simultaneously, the output won't garble
t1 = threading.Thread(target=u1.send, args=("Hello!", ))
t2 = threading.Thread(target=u2.send, args=("Hi Alice!", ))

t1.start()
t2.start()
t1.join()
t2.join()
