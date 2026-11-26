from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)

    reference: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    nom: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    prix_unitaire: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    unite: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="prestation",
    )

    actif: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        server_default="true",
    )

    cree_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
