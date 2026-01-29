
from abc import ABC, abstractmethod
from enum import Enum
import uuid


class TransactionStatus(Enum):
    CREATED = "CREATED"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"

class Transaction:

    def __init__(self, amount: float):
        self.id = str(uuid.uuid4())
        self.amount = amount
        self.status = TransactionStatus.CREATED
        self.failure_reason = None

    def mark_processing(self):
        self.status = TransactionStatus.PROCESSING

    def mark_success(self):
        self.status = TransactionStatus.SUCCESS

    def mark_failed(self):
        self.status = TransactionStatus.FAILED
    
    def mark_refunded(self):
        self.status = TransactionStatus.REFUNDED

# stargegy pattern

class PayementMethod(ABC):
    @abstractmethod
    def pay(self, amount: float) -> None:
        pass

    @abstractmethod
    def refund(self, amount: float) -> None:
        pass

class CreditCardPayment(PayementMethod):
    def pay(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Invalid amount")

        print(f"[CreditCard] Charged amount {amount}")

    def refund(self, amount: float) -> None:
        print(f"[CreditCard] refunded amount {amount}")

class UPIPayment(PayementMethod):
    def pay(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Invalid amount")

        print(f"[UPI] Charged amount {amount}")

    def refund(self, amount: float) -> None:
        print(f"[UPI] refunded amount {amount}")

# Payment Service

class PaymentService:
    def __init__(self, payment_method: PayementMethod):
        self.payment_method = payment_method

    def process_payment(self, transaction: Transaction) -> Transaction:

        try:
            transaction.mark_processing()
            self.payment_method.pay(transaction.amount)
            transaction.mark_success()
        except Exception as e:
            transaction.mark_failed()
        return transaction

    def refund_payment(self, transaction: Transaction) -> Transaction:

        if transaction.status != TransactionStatus.SUCCESS:
            raise RuntimeError("Refund not allowed for tihs transaction")

        self.payment_method.refund(transaction.amount)
        transaction.mark_refunded()
        return transaction
    
if __name__ == "__main__":
    txn = Transaction(amount=500)
    service = PaymentService(CreditCardPayment())
    service.process_payment(txn)

    if txn.status == TransactionStatus.SUCCESS:
        service.refund_payment(txn)
