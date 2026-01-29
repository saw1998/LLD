
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Dict, Mapping, Type


@dataclass(frozen=True)
class PaymentRequest:
    amount : float
    currency : str
    metadata : Mapping[str, str]

@dataclass(frozen=True)
class PaymentResult:
    success : bool
    transaction_id : str | None = None
    error_message : str | None = None

# class PaymentProvider(Enum):
#     STRIPE = "stripe"
#     PAYPAL = "paypal"
#     SQUARE = "square"

class PaymentGateway(ABC):
    # registry : Dict[PaymentProvider, Type["PaymentGateway"]] = {}

    # def __init_subclass__(cls,*, provider : PaymentProvider, **kwargs):
    #     super().__init_subclass__(**kwargs)
        
    #     if provider in cls.registry:
    #         raise ValueError(f"Duplicate provider registration : {provider}")

    #     cls.registry[provider] = cls

    @abstractmethod
    def charge(self, request : PaymentRequest) -> PaymentResult:
        pass

# external sdk

class StripeSDK:
    def make_payment(self, amount_cents: int, currency: str):
        return {"id": "stripe_txn_123", "status":"success"}

class PayPalSDK:
    def pay(self, amount: float, currency_code : str):
        return {"txn": "paypal_txn_456", "ok":True}

class SquareSDK:
    def process(self, payload: dict):
        return {"transactionId": "square_txn_789", "success" : True}

# Adapter pattern
class StripePaymentAdapter(PaymentGateway):
    def __init__(self, stripe_sdk: StripeSDK):
        self.stripe = stripe_sdk
    
    def charge(self, request: PaymentRequest) -> PaymentResult:
        try:
            response = self.stripe.make_payment(
                amount_cents=int(request.amount * 100),
                currency=request.currency
            )
            return PaymentResult(
                success=True,
                transaction_id=response["id"]
            )
        except Exception as e:
            return PaymentResult(False, None, str(e))

# paypal adapter
class PaypPalPaymentAdapter(PaymentGateway):
    def __init__(self, paypal_sdk : PayPalSDK):
        self.paypal = paypal_sdk
    
    def charge(self, request: PaymentRequest) -> PaymentResult:
        try:
            response = self.paypal.pay(amount=request.amount, currency_code=request.currency)
            return PaymentResult(
                success=True,
                transaction_id=response["txn"]
            )
        except Exception as e:
            return PaymentResult(False, None, str(e))

# squareSdk adapter
class SquarePaymentAdapter(PaymentGateway):
    def __init__(self, square_sdk : SquareSDK):
        self.square = square_sdk
    
    def charge(self, request: PaymentRequest) -> PaymentResult:
        try:
            response = self.square.process({
                "amount" : request.amount,
                "currency" : request.currency
            })
            return PaymentResult(
                success=True,
                transaction_id=response["transactionId"]
            )
        except Exception as e:
            return PaymentResult(False, None, str(e))
    
# factory
class PaymentGatewayFactory:
    def __init__(self):
        self._registry : Dict[str, Callable[[], PaymentGateway]] = {}

    def register(self, name: str, creator: Callable[[], PaymentGateway]) -> None:
        if name in self._registry:
            raise ValueError(f"Gateway already registered: {name}")
        self._registry[name] = creator

    @staticmethod
    def create(provider: PaymentProvider) -> PaymentGateway:
        try:
            return PaymentGateway.registry[provider]()
        except KeyError:
            raise ValueError(f"Unsupported provider: {provider}")


class PaymentService:
    def __init__(self, gateway : PaymentGateway):
        self.gateway = gateway
    
    def process_payment(self, request: PaymentRequest) -> PaymentResult:
        return self.gateway.charge(request)


if __name__ == "__main__":
    request = PaymentRequest(
        amount=99.99,
        currency="USD",
        metadata={"order_id":"ORD_01"}
    )

    gateway = PaymentGatewayFactory.create(PaymentProvider.STRIPE)
    service = PaymentService(gateway)

    result = service.process_payment(request)
    print(result)
