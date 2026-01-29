"""
SQLAlchemy base Model with common functionality.

WHY BASE MODEL:
- DRY prinicple - common columns defined once
- Consistent table naming convention
- Audit fields (created_at, updated_at) on all tables
- Provides __repr__ for debugging
"""
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, declared_attr, Mapped, mapped_column
from sqlalchemy import DateTime, func

class Base(DeclarativeBase):
    """
    Base class for all the sqlalchemy models.

    Using DeclaracriveBase for:
    - Better type hints support
    - Cleaner syntax with mapped types
    - Future compatibility
    """

    # Automatically generate table name from class name
    @declared_attr.directive
    def __tablename__(cls) -> str:
        """
        Convert camelcase to snakecase for table names.
        Example: OrderItem -> order_item
        """

        name = cls.__name__
        return "".join(
            ['_' + c.lower() if c.isupper() else c for c in name]
        ).lstrip('_')

    created_at : Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default=func.now(), nullable=False)
    updated_at : Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default=func.now(), nullable=False)


    def __repr__(self) -> str:
        """Helpful representation for debugging."""
        columns = ", ".join(
            f"{col.name}={getattr(self, col.name)!r}"
            for col in self.__table__.columns
            if col.name not in ('created_at', 'updated_at')
        )
        return f"{self.__class__.__name__}({columns})"