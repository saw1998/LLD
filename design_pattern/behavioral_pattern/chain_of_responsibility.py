
from abc import ABC, abstractmethod


class Handler(ABC):
    def __init__(self):
        self._next_handler = None
    
    def set_next(self, handler):
        self._next_handler = handler
        return handler
    
    @abstractmethod
    def handle(self, request):
        if self._next_handler:
            return self._next_handler.handle(request)
        return None

class AuthHandler(Handler):
    def handle(self, request):
        if request.get("user") != "admin":
            return  "403 Forbidden"
        print("Auth passed...")
        return super().handle(request)

class ValidationHandler(Handler):
    def handle(self, request):
        if not request.get("data"):
            return "400 Bad Request"
        print("Validation passed...")
        return super().handle(request)

class ControllerHandler(Handler):
    def handle(self, request):
        return "200 OK: Request processed"

# usage
# build chain: Auth -> Validation -> Controller

chain = AuthHandler()
chain.set_next(ValidationHandler()).set_next(ControllerHandler())

req = {"user": "admin", "data" : "Hello"}
print(chain.handle(req))