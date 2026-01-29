"""
User Model with security considerations.

Why these choices:
- Password never stored in plain text
- Email uniqueness enforced at DB level
- Separate profile data allows flexible user info
"""

from typing import List, Optional
from sqlalchemy import Boolean, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ecommerce_app.db.base import Base


class User(Base):
    """
    User entity with authentication support.
    
    Security considerations:
    1. Password hashing handled in service layer
    2. Email verified flag for account activation
    3. is_active for soft disable without deletion
    """
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Authentication
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True  # Fast lookup for login
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Profile
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    # Account status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Relationships
    orders: Mapped[List["Order"]] = relationship(
        back_populates="user",
        lazy="dynamic"  # For pagination on user's orders
    )
    addresses: Mapped[List["Address"]] = relationship(
        back_populates="user",
        lazy="selectin"
    )

    @property
    def full_name(self) -> str:
        """Computed property for convenience."""
        return f"{self.first_name} {self.last_name}"


class Address(Base):
    """User shipping/billing address."""
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(nullable=False)
    
    address_type: Mapped[str] = mapped_column(String(20), nullable=False)  # shipping/billing
    street_address: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationship
    user: Mapped["User"] = relationship(back_populates="addresses")
    
    __table_args__ = (
        Index("idx_address_user", "user_id"),
    )