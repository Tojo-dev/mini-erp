import sqlalchemy as sa
from alembic import op


revision = "0001_clients"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "clients",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("telephone", sa.String(length=30), nullable=True),
        sa.Column("adresse", sa.String(length=255), nullable=True),
        sa.Column(
            "plafond_credit",
            sa.Numeric(precision=14, scale=2),
            nullable=False,
        ),
        sa.Column("actif", sa.Boolean(), nullable=False),
        sa.Column(
            "cree_le",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("ix_clients_id", "clients", ["id"], unique=False)
    op.create_index("ix_clients_nom", "clients", ["nom"], unique=False)


def downgrade():
    op.drop_index("ix_clients_nom", table_name="clients")
    op.drop_index("ix_clients_id", table_name="clients")
    op.drop_table("clients")
