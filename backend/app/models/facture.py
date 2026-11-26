from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Facture(Base):
    __tablename__ = "factures"

    __table_args__ = (
        CheckConstraint(
            "type IN ('ACOMPTE', 'INTERMEDIAIRE', 'SOLDE')",
            name="ck_factures_type",
        ),
        CheckConstraint(
            "statut IN ('BROUILLON', 'EMISE', "
            "'PARTIELLEMENT_PAYEE', 'PAYEE', 'ANNULEE')",
            name="ck_factures_statut",
        ),
        CheckConstraint(
            "taux_tva >= 0 AND taux_tva <= 100",
            name="ck_factures_taux_tva",
        ),
        CheckConstraint(
            "total_ht >= 0 AND montant_tva >= 0 AND total_ttc >= 0",
            name="ck_factures_montants_positifs",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    numero: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    devis_id: Mapped[int] = mapped_column(
        ForeignKey("devis.id"),
        nullable=False,
        index=True,
    )

    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"),
        nullable=False,
        index=True,
    )

    type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    statut: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="BROUILLON",
    )

    date_facture: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        default=date.today,
    )

    date_echeance: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    taux_tva: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    total_ht: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    montant_tva: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    total_ttc: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    mode_acompte: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    valeur_acompte: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    cree_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    emise_le: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    devis: Mapped["Devis"] = relationship()

    client: Mapped["Client"] = relationship()

    lignes: Mapped[list["LigneFacture"]] = relationship(
        back_populates="facture",
        cascade="all, delete-orphan",
        order_by="LigneFacture.id",
    )

    paiements: Mapped[list["Paiement"]] = relationship(
        back_populates="facture",
        cascade="all, delete-orphan",
        order_by="Paiement.id",
    )

    @property
    def solde_du(self) -> Decimal:
        total_paye = sum(
            (paiement.montant for paiement in self.paiements),
            Decimal("0.00"),
        )
        solde = self.total_ttc - total_paye

        return solde.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

class LigneFacture(Base):
    __tablename__ = "lignes_facture"

    __table_args__ = (
        CheckConstraint(
            "quantite > 0",
            name="ck_lignes_facture_quantite_positive",
        ),
        CheckConstraint(
            "prix_unitaire >= 0 AND montant_ht >= 0",
            name="ck_lignes_facture_montants_positifs",
        ),
        CheckConstraint(
            "taux_tva >= 0 AND taux_tva <= 100",
            name="ck_lignes_facture_taux_tva",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    facture_id: Mapped[int] = mapped_column(
        ForeignKey("factures.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    ligne_devis_id: Mapped[int | None] = mapped_column(
        ForeignKey("lignes_devis.id"),
        nullable=True,
        index=True,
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

    taux_tva: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    montant_ht: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    facture: Mapped["Facture"] = relationship(
        back_populates="lignes"
    )

    ligne_devis: Mapped["LigneDevis | None"] = relationship()


class Paiement(Base):
    __tablename__ = "paiements"

    __table_args__ = (
        CheckConstraint(
            "montant > 0",
            name="ck_paiements_montant_positif",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    facture_id: Mapped[int] = mapped_column(
        ForeignKey("factures.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    date_paiement: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        default=date.today,
    )

    montant: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    mode_paiement: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    reference_paiement: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    cree_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    facture: Mapped["Facture"] = relationship(
        back_populates="paiements"
    )
