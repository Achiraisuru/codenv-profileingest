from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from src.db.session import get_session
from src.main import app


class WorkingSession:
    def execute(self, *args: object) -> None:
        return None


class BrokenSession:
    def execute(self, *args: object) -> None:
        raise OperationalError("SELECT 1", {}, Exception("database is down"))


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_live(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_database_works(client: TestClient) -> None:
    app.dependency_overrides[get_session] = WorkingSession

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_not_ready_when_database_is_down(client: TestClient) -> None:
    app.dependency_overrides[get_session] = BrokenSession

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "failed_check": "database"}
