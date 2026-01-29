'''
1. Adapter Pattern
Concept: Allows objects with incompatible interfaces to collaborate. It acts as a wrapper (like a travel power adapter).
Use Case: Integrating a new analytics library that expects JSON into a legacy system that outputs XML.

Thread Safety: The Adapter often wraps a legacy object. If that legacy object isn't thread-safe, the Adapter can add a lock to serialize access.
'''
import os

# The target (what client expect)
class PaymentProcessor:
    def process_payment(self, amount):
        pass

# The adaptee (the incompatible 3rd party class)
class LegacyBankAPI:
    def pay_via_xml(self, xml_data):
        print(f"Legacy Back: Processing {xml_data}")


# The adapter (Thread safe wrapper)
class BankAdapter(PaymentProcessor):
    def __init__(self, legacy_api: LegacyBankAPI):
        self.legacy_api = legacy_api
    
    def process_payment(self, amount):
        xml_payload = f"<amount>{amount}</amount>"
        self.legacy_api.pay_via_xml(xml_payload)


# usage
legacy = LegacyBankAPI()
adapter = BankAdapter(legacy)

adapter.process_payment(100)