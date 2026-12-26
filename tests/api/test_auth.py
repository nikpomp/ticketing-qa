import base64
import json
from uuid import uuid4

import pytest

from tests.conftest import PASSWORD


def registration(**changes):
    return {"name": "QA", "email": f"qa-{uuid4().hex[:12]}@example.com", "password": PASSWORD, **changes}


@pytest.mark.smoke
def test_register_login_and_read_profile(user):
    profile = user.get("/auth/me").json()
    assert profile["email"] == user.email and profile["role"] == "user"
    assert "password" not in json.dumps(profile)


@pytest.mark.parametrize("changes", [
    {"email": "not-an-email"}, {"email": ""}, {"name": ""}, {"password": "a" * 7}, {"password": "a" * 129},
])
def test_invalid_registration_is_rejected(anonymous, changes):
    assert anonymous.post("/auth/register", json=registration(**changes)).status_code == 422


@pytest.mark.parametrize("length", [8, 128])
def test_password_length_boundaries_are_accepted(anonymous, length):
    assert anonymous.post("/auth/register", json=registration(password="a" * length)).status_code == 201


def test_email_is_unique_ignoring_case(anonymous, user):
    assert anonymous.post("/auth/register", json=registration(email=user.email.upper())).status_code == 409


def test_client_cannot_choose_the_admin_role(anonymous):
    response = anonymous.post("/auth/register", json=registration(role="admin"))
    assert response.status_code == 201 and response.json()["role"] == "user"


def test_login_errors_do_not_reveal_which_emails_exist(anonymous, user):
    wrong_password = anonymous.post("/auth/login", json={"email": user.email, "password": "wrong-pass"})
    unknown_email = anonymous.post("/auth/login", json={"email": "nobody@example.com", "password": "wrong-pass"})
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def forged_token(user):
    """The user's own token with the role changed and the signature left as it was."""
    header, payload, signature = user.headers["Authorization"].split()[1].split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=="))
    data["role"] = "admin"
    return ".".join([header, base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("="), signature])


def test_bad_tokens_are_rejected(anonymous, user):
    for value in (None, "Bearer", "Bearer abc", f"Bearer {forged_token(user)}"):
        headers = {"Authorization": value} if value else {}
        assert anonymous.get("/events", headers=headers).status_code == 401, value


@pytest.mark.regression
def test_blank_name_is_rejected(anonymous):
    """BUG-03"""
    assert anonymous.post("/auth/register", json=registration(name="   ")).status_code == 422
