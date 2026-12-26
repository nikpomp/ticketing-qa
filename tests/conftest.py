"""Shared set-up. Each test creates its own users and events, so tests can run in any order."""
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
UI_URL = os.environ.get("UI_URL", "http://127.0.0.1:5173")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "password123")  # demo account from the app's seed script
PASSWORD = "Str0ng-pass"


def in_days(days: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


class Api(httpx.Client):
    """An HTTP client that is optionally logged in."""

    def __init__(self, email: str | None = None, password: str = PASSWORD):
        super().__init__(base_url=f"{API_URL}/api", timeout=10)
        self.email = email
        if email:
            response = self.post("/auth/login", json={"email": email, "password": password})
            response.raise_for_status()
            self.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

    def seats(self, event_id: int) -> int:
        return self.get(f"/events/{event_id}").json()["seats_available"]


@pytest.fixture(scope="session")
def admin():
    client = Api(ADMIN_EMAIL, ADMIN_PASSWORD)
    yield client
    client.close()


@pytest.fixture(scope="session")
def anonymous():
    client = Api()
    yield client
    client.close()


@pytest.fixture
def new_user(anonymous):
    clients = []

    def create() -> Api:
        email = f"qa-{uuid4().hex[:12]}@example.com"
        body = {"name": "QA User", "email": email, "password": PASSWORD}
        assert anonymous.post("/auth/register", json=body).status_code == 201
        clients.append(Api(email))
        return clients[-1]

    yield create
    for client in clients:
        client.close()


@pytest.fixture
def user(new_user):
    return new_user()


@pytest.fixture
def event_body():
    def build(**changes) -> dict:
        tag = uuid4().hex[:10]
        return {"code": f"QA-{tag}", "name": f"QA event {tag}", "venue": "Test Hall", "category": "concert",
                "starts_at": in_days(10), "price": "25.50", "seats_available": 5, **changes}
    return build


@pytest.fixture
def new_event(admin, event_body):
    def create(**changes) -> dict:
        response = admin.post("/events", json=event_body(**changes))
        assert response.status_code == 201, response.text
        return response.json()
    return create
