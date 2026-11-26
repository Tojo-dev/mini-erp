from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import Date, DateTime, CheckConstraint, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from decimal import Decimal
from app.db.session import Base


class Devis(Base):
    __tablename__ = "devis"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False, index=True
    )
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"), nullable=False, index=True
    )
    date_devis: Mapped[date] = mapped_column(
        Date, nullable=False, default=date.today
    )
    date_validite: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    statut: Mapped[str] = mapped_column(
        String(20), nullable=False, default="BROUILLON"
    )
    notes: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )
    cree_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    lignes: Mapped[list["LigneDevis"]] = relationship(
        back_populates="devis",
        cascade="all, delete-orphan",
        order_by="LigneDevis.id",
    )

    @property
    def total_ht(self) -> Decimal:
        total = sum(
            (
                ligne.quantite * ligne.prix_unitaire
                for ligne in self.lignes
            ),
            Decimal("0.00"),
        )
        return total.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

class LigneDevis(Base):
    __tablename__ = "lignes_devis"
    __table_args__ = (
        CheckConstraint(
            "(produit_id IS NOT NULL AND service_id IS NULL) OR "
            "(produit_id IS NULL AND service_id IS NOT NULL)",
            name="ck_lignes_devis_produit_ou_service",
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)

    devis_id: Mapped[int] = mapped_column(
        ForeignKey("devis.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    produit_id: Mapped[int | None] = mapped_column(
        ForeignKey("produits.id"),
        nullable=True,
    )
    service_id: Mapped[int | None] = mapped_column(
        ForeignKey("services.id"),
        nullable=True,
    )
    reference_produit: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    reference_service: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    designation: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    unite: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    quantite: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )
    prix_unitaire: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )



    devis: Mapped["Devis"] = relationship(back_populates="lignes")
