import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.ratelimit import reset_rate_limits
from app.db.session import get_db, get_session_factory
from app.integrations.payments import SandboxProvider, get_payment_provider
from app.integrations.storage import LocalDiskStorage, get_storage
from app.integrations.email import get_email_sender
from app.main import app
from app.models.base import Base


class CapturingSender:
    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def send_password_reset(self, to: str, token: str) -> None:
        self.sent.append((to, token))


@pytest.fixture()
def ctx(tmp_path):
    engine = sa.create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    def _db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    sender = CapturingSender()
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_email_sender] = lambda: sender
    app.dependency_overrides[get_session_factory] = lambda: Session
    app.dependency_overrides[get_payment_provider] = lambda: SandboxProvider("test-secret")
    storage = LocalDiskStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    reset_rate_limits()
    client = TestClient(app, headers={"x-requested-with": "aakaro-web"})
    yield client, sender, Session
    app.dependency_overrides.clear()


REG = {"email": "Ana@Example.com", "password": "correct-horse-1", "full_name": "Ana Test"}
