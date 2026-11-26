"""devis produits et services

Revision ID: d0b48ec0d827
Revises: 36689346a80a
Create Date: 2026-11-25 15:19:24.465932

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd0b48ec0d827'
down_revision: Union[str, Sequence[str], None] = '36689346a80a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Ajouter les champs destinÃ©s aux services
    op.add_column(
        "lignes_devis",
        sa.Column("service_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "lignes_devis",
        sa.Column(
            "reference_service",
            sa.String(length=50),
            nullable=True,
        ),
    )
    # Conserver les donnÃ©es existantes et autoriser les lignes de service
    op.alter_column(
        "lignes_devis",
        "produit_id",
        existing_type=sa.INTEGER(),
        nullable=True,
    )
    op.alter_column(
        "lignes_devis",
        "reference_produit",
        existing_type=sa.VARCHAR(length=50),
        nullable=True,
    )
    # Nommer explicitement la clÃ© Ã©trangÃ¨re
    op.create_foreign_key(
        "fk_lignes_devis_service_id",
        "lignes_devis",
        "services",
        ["service_id"],
        ["id"],
    )
    # Une ligne doit rÃ©fÃ©rencer exactement un produit ou un service
    op.create_check_constraint(
        "ck_lignes_devis_produit_ou_service",
        "lignes_devis",
        "(produit_id IS NOT NULL AND service_id IS NULL) OR "
        "(produit_id IS NULL AND service_id IS NOT NULL)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "ck_lignes_devis_produit_ou_service",
        "lignes_devis",
        type_="check",
    )
    op.drop_constraint(
        "fk_lignes_devis_service_id",
        "lignes_devis",
        type_="foreignkey",
    )
    op.drop_column("lignes_devis", "reference_service")
    op.drop_column("lignes_devis", "service_id")

    op.alter_column(
        "lignes_devis",
        "reference_produit",
        existing_type=sa.VARCHAR(length=50),
        nullable=False,
    )
    op.alter_column(
        "lignes_devis",
        "produit_id",
        existing_type=sa.INTEGER(),
        nullable=False,
    )
