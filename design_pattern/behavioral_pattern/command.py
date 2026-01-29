
from abc import ABC, abstractmethod


class Command(ABC):
    @abstractmethod
    def execute(self):
        pass

class Light:
    def turn_on(self) :
        print("Light is ON")

    def turn_off(self) :
        print("Light is Off")


class LightOnCommand(Command):
    def __init__(self, light: Light):
        self.light = light
    
    def execute(self):
        self.light.turn_on()

class LightOffCommand(Command):
    def __init__(self, light : Light):
        self.light = light

    def execute(self):
        self.light.turn_off()


# Invoker (Remote control)
class RemoteControl:
    def __init__(self):
        self.history = [] #for undo logic

    def press_button(self, command : Command):
        self.history.append(command)
        command.execute()

light = Light()
on_cmd = LightOnCommand(light)
off_cmd = LightOffCommand(light)

remote = RemoteControl()
remote.press_button(on_cmd)
remote.press_button(off_cmd)