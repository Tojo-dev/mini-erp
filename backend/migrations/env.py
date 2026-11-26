
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import URL, create_engine

from app.core.config import settings
from app.db.session import Base, engine

from app.models.client import Client
from app.models.produit import Produit
from app.models.devis import Devis, LigneDevis
from app.models.service import Service


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def obtenir_engine_migrations():
    """
    Utilise la base de test uniquement si ALEMBIC_USE_TEST_DB=1.
    Sinon, conserve la connexion habituelle de l'application.
    """
    if os.getenv("ALEMBIC_USE_TEST_DB") == "1":
        url_test = URL.create(
            drivername="postgresql+psycopg",
            username=settings.postgres_user,
            password=settings.postgres_password,
            host=settings.postgres_host,
            port=settings.postgres_port,
            database="mini_erp_test",
        )
        return create_engine(url_test, pool_pre_ping=True)

    return engine


def run_migrations_offline():
    migration_engine = obtenir_engine_migrations()

    try:
        context.configure(
            url=migration_engine.url.render_as_string(
                hide_password=False
            ),
            target_metadata=target_metadata,
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()
    finally:
        if migration_engine is not engine:
            migration_engine.dispose()


def run_migrations_online():
    migration_engine = obtenir_engine_migrations()

    try:
        with migration_engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        if migration_engine is not engine:
            migration_engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
