
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Product:
    code : str
    name : str
    price : int


class Inventory:
    def __init__(self):
        self.items : Dict[str, int] = {}
    
    def add(self, product_code: str, qty :int):
        self.items[product_code] = self.items.get(product_code, 0) + qty

    def has_stock(self, product_code: str) -> bool:
        return self.items.get(product_code, 0) > 0

    def deduct(self, product_code: str):
        if not self.has_stock(product_code):
            raise ValueError("Out of stock")
        self.items[product_code] -= 1

class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount : int) -> bool:
        pass

class CashPayment(PaymentMethod):
    def pay(self, amount: int) -> bool:
        return True #assume cash inserted successfully

class CardPayment(PaymentMethod):
    def pay(self, amount: int) -> bool:
        return True #assume cash inserted successfully

# state pattern
class VendingState(ABC):
    @abstractmethod
    def select_product(self, machine, product_code : str):
        pass

    @abstractmethod
    def insert_payment(self, machine, method:PaymentMethod):
        pass

    @abstractmethod
    def dispense(self, machine):
        pass

class IdleState(VendingState):
    def select_product(self, machine : 'VendingMachine', product_code: str):
        if product_code not in machine.products:
            raise ValueError("Invalid product")
        if not machine.inventory.has_stock(product_code):
            raise ValueError("Product out of stock")
        
        machine.selected_product = machine.products[product_code]
        machine.set_state(HasSelectionState())

    def insert_payment(self, machine, method: PaymentMethod):
        raise RuntimeError("Select Product first")
    
    def dispense(self, machine):
        raise RuntimeError("No product selected")

class HasSelectionState(VendingState):
    def select_product(self, machine, product_code: str):
        raise RuntimeError("Product already selected")
    
    def insert_payment(self, machine : 'VendingMachine', method: PaymentMethod):
        price = machine.selected_product.price
        if not method.pay(price):
            raise RuntimeError("payment failed")

        machine.balance += price
        machine.set_state(DispenseState())

    def dispense(self, machine):
        raise RuntimeError("payment required")

class DispenseState(VendingState):
    def select_product(self, machine, product_code: str):
        raise RuntimeError("Dispensing in progress")

    def insert_payment(self, machine, method: PaymentMethod):
        raise RuntimeError("Already Paid")

    def dispense(self, machine: 'VendingMachine'):
        product = machine.selected_product
        machine.inventory.deduct(product.code)

        change = machine.balance - product.price
        machine.balance = 0
        machine.selected_product = None

        machine.set_state(IdleState())
        return product, change


class VendingMachine:
    def __init__(self):
        self.state : VendingState = IdleState()
        self.products: Dict[str, Product] = {}
        self.inventory = Inventory()
        self.selected_product : Optional[Product] = None
        self.balance: int = 0
    
    def set_state(self, state:'VendingState'):
        self.state = state
    
    def select_product(self, product_code: str):
        self.state.select_product(self, product_code)

    def insert_payment(self, method: PaymentMethod):
        self.state.insert_payment(self, method)

    def dispense(self):
        return self.state.dispense(self)
    
vm = VendingMachine()

coke = Product("C1", "Coke", 150)
vm.add_product(coke, 5)

vm.select_product("C1")
vm.insert_payment(CashPayment())
product, change = vm.dispense()

print(product.name, change)
