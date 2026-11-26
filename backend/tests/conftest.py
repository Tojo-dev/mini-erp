
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.main import app
from app.api.v1.services import obtenir_db


@pytest.fixture(scope="session")
def test_engine():
    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.postgres_user,
        password=settings.postgres_password,
        host=settings.postgres_host,
        port=settings.postgres_port,
        database="mini_erp_test",
    )

    engine = create_engine(url, pool_pre_ping=True)

    if engine.url.database != "mini_erp_test":
        engine.dispose()
        raise RuntimeError(
            "Les tests doivent utiliser exclusivement mini_erp_test."
        )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint",
    )

    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    def obtenir_db_test():
        yield db_session

    app.dependency_overrides[obtenir_db] = obtenir_db_test

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
