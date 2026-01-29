"""
Product Model

Why these design choices:
- Explicit column types for database optimization
- Indexes on searchable fields for query performance
- CheckConstraints for data integrety at DB level
- Soft delete support via is_active flag
"""


from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, CheckConstraint, Index, Numeric, String, Text
from app.db.base import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship

# if TYPE_CHECKING:
#     from app

class Product(Base):
    """
    Product entity
    
    Design decisions:
    1. Using Decimal for price - avoids floating point precision issues
    2. SKU as unique identifier - Business requirement fro inventory
    3. Stock tracking at product level - Simple inventory management
    """

    id : Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Core fields
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    sku : Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    price : Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Inventory
    stock_quantity : Mapped[int] = mapped_column(default=0, nullable=False)

    # Category
    category : Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Soft delete - Preserves data integratiy for historical orders
    is_active : Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    order_items : Mapped[List["OrderItem"]] = relationship(
        back_populates="product",
        lazy="selectin" #eager load for common access patterns
    )

    # table level constraints and indexes
    __table_args__ = (
        # Data integrity constraints - Enforced at DB level
        CheckConstraint("price >= 0", name="positive_price"),
        CheckConstraint("stock_quantity >= 0", name="non_negative_stock"),

        # Indexes for common query patterns
        Index("idx_product_category", "category"),
        Index("idx_product_active", "is_active"),
        Index("idx_product_name_search", "name")
    )


class Category(Base):
    """
    Product category for organization.
    Separate table allows for category hierarchy and metadata.
    """

    id : Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name : Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description : Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parent_id : Mapped[Optional[int]] = mapped_column(nullable=True) #for hierarchy