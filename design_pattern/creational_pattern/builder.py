'''
4. Builder Pattern
Concept: Separates the construction of a complex object from its representation. It allows you to construct objects step-by-step.
Use Case: Building a complex SQL query, Generating an HTML page, Configuring a Computer (RAM, CPU, GPU).

Thread Safety: Builders are usually stateful (they hold the configuration as you build it).

Thread-Confined: Best practice is to create a new Builder instance for every thread/request.
Shared Director: If multiple threads share a Director that modifies a single Builder, you need locking (demonstrated below).
'''

from abc import ABC


# the complex product
class Computer:
    def __init__(self):
        self.cpu = None
        self.ram = None
        self.storate = None
        # self.parts = []
    
    def __str__(self):
        return (
            f"CPU : {self.cpu}, Ram: {self.ram}, storage: {self.storate}"
        )

class ComputerBuilder:
    def __init__(self):
        self.computer = Computer()
    
    def set_cpu(self, cpu):
        self.computer.cpu = cpu
        return self
    
    def set_ram(self, ram):
        self.computer.ram = ram
        return self
    
    def set_storate(self, storage):
        self.computer.storate = storage
        return self
    
    def build(self):
        return self.computer


builder = ComputerBuilder()

gaming_pc = (
    builder
    .set_cpu("Intel 9")
    .set_ram("32GB")
    .set_storate("1TB")
    .build()
)

print(gaming_pc)