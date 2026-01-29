# ProductType <enum>
- Organic
- Electronic

# Coupon
- id
- code
- discountPercentage

# PricingStrategy <interface>
- get_price(product: Product) 

# QuantityBasedPricing(PricingStrategy) 

# Product
- id
- name
- base_price
- productType
- quantity


# ShoppingCart
- products : list[Products]
- add_product(product : Product) -> bool
- remove_product(product: Product) -> bool

# Inventory
- products : list[Products]
- get_product(name : str, qty : int) -> bool
- add_products(list[Products]) -> bool


# Shop
- inventory : Inventory
- pricingStragety
- coupons : list[Coupon]
- get_total_cost()

# NotificationType:
- item-added
- item-removed
- LOW_STOCK
- OUT_OF_STOCK
- PRICE_DROP
- COUPON_ADDED

# Notification
- notificationType : NotificationType
- data : dict
- timestamp : datetime

# Observer<interface>
- update(self, notification: Notification)

Subject



<!-- ai -->

┌────────────────────────────────────────────────────────────────────┐
│                      STRATEGY PATTERN                               │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   ┌───────────────────────────┐                                    │
│   │   DiscountStrategy (ABC)  │                                    │
│   ├───────────────────────────┤                                    │
│   │ + calculate_discount()    │                                    │
│   │ + is_applicable()         │                                    │
│   │ + description             │                                    │
│   └───────────┬───────────────┘                                    │
│               │                                                     │
│   ┌───────────┼───────────┬───────────────┬────────────────┐       │
│   ▼           ▼           ▼               ▼                │       │
│ ┌─────────┐ ┌──────────┐ ┌─────────────┐ ┌──────────────┐ │       │
│ │Percent- │ │Fixed     │ │BuyXGetY     │ │Category      │ │       │
│ │Discount │ │Amount    │ │Discount     │ │Discount      │ │       │
│ └─────────┘ └──────────┘ └─────────────┘ └──────────────┘ │       │
│                                                             │       │
├─────────────────────────────────────────────────────────────┼──────┤
│                      OBSERVER PATTERN                        │      │
├─────────────────────────────────────────────────────────────┼──────┤
│                                                             │       │
│   ┌─────────────────┐          ┌───────────────────┐       │       │
│   │   Subject       │          │   Observer (ABC)  │       │       │
│   ├─────────────────┤          ├───────────────────┤       │       │
│   │ - observers[]   │          │ + update()        │       │       │
│   │ + attach()      │◄─────────┤                   │       │       │
│   │ + detach()      │          └─────────┬─────────┘       │       │
│   │ + notify()      │                    │                 │       │
│   └────────┬────────┘          ┌─────────┼─────────┐       │       │
│            │                   ▼         ▼         ▼       │       │
│   ┌────────┴────────┐   ┌──────────┐ ┌───────┐ ┌───────┐  │       │
│   │                 │   │Email     │ │SMS    │ │Logger │  │       │
│   │                 │   │Notifier  │ │Notify │ │       │  │       │
│   ▼                 ▼   └──────────┘ └───────┘ └───────┘  │       │
│ ┌───────────┐ ┌───────────┐                                │       │
│ │ Inventory │ │  Shopping │                                │       │
│ │           │ │   Cart    │                                │       │
│ └───────────┘ └───────────┘                                │       │
│                                                             │       │
├─────────────────────────────────────────────────────────────┴──────┤
│                      COMPOSITION                                    │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   ShoppingCart ──┬──→ CartItem[] ──→ Product                       │
│        │         │                                                  │
│        │         ├──→ Coupon[] ──→ DiscountStrategy                │
│        │         │                                                  │
│        │         ├──→ TaxCalculator                                │
│        │         │                                                  │
│        │         ├──→ ShippingCalculator                           │
│        │         │                                                  │
│        └─────────┴──→ Inventory                                    │
│                                                                     │
└────────────────────────────────────────────────────────────────────┘