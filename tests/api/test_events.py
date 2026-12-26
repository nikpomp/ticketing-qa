from datetime import datetime
from uuid import uuid4

import pytest

from tests.conftest import in_days


@pytest.mark.smoke
def test_admin_creates_and_user_sees_event(user, new_event):
    event = new_event()
    assert event["id"] in [e["id"] for e in user.get("/events").json()]
    fetched = user.get(f"/events/{event['id']}").json()
    # The same moment may come back with a different UTC offset.
    assert datetime.fromisoformat(fetched.pop("starts_at")) == datetime.fromisoformat(event.pop("starts_at"))
    assert fetched == event


@pytest.mark.parametrize("method, path, body", [
    ("POST", "/events", {}), ("PUT", "/events/{id}", {"name": "Hacked"}),
    ("DELETE", "/events/{id}", None), ("POST", "/events/{id}/add-seats", {"seats": 5}),
])
def test_only_admins_can_change_events(user, anonymous, new_event, event_body, method, path, body):
    path = path.format(id=new_event()["id"])
    body = event_body() if path == "/events" else body
    assert user.request(method, path, json=body).status_code == 403
    assert anonymous.request(method, path, json=body).status_code == 401


@pytest.mark.parametrize("changes", [
    {"price": "-0.01"}, {"price": "1.999"}, {"price": "abc"}, {"seats_available": -1}, {"seats_available": 1.5},
    {"code": "  "}, {"code": "x" * 33}, {"name": ""}, {"starts_at": "tomorrow"}, {"starts_at": None},
])
def test_invalid_event_is_rejected(admin, event_body, changes):
    assert admin.post("/events", json=event_body(**changes)).status_code == 422


def test_boundary_values_are_accepted(new_event):
    event = new_event(price="0", seats_available=0, code=uuid4().hex)
    assert float(event["price"]) == 0 and event["seats_available"] == 0


def test_event_code_is_unique_ignoring_case(admin, new_event, event_body):
    first, second = new_event(), new_event()
    assert admin.post("/events", json=event_body(code=first["code"].lower())).status_code == 409
    assert admin.put(f"/events/{second['id']}", json={"code": first["code"]}).status_code == 409


def test_search_combines_filters(user, new_event):
    hit = new_event(venue="Zephyr Dome", price="50.00", category="sports", starts_at=in_days(20))
    new_event(venue="Zephyr Dome", price="500.00", category="sports", starts_at=in_days(20))
    new_event(venue="Zephyr Dome", price="50.00", category="theatre", starts_at=in_days(20))
    params = {"name": hit["name"][:12].upper(), "venue": "zephyr", "category": "sports", "min_price": 50,
              "max_price": 50, "date_from": in_days(19), "date_to": in_days(21)}
    found = [e["id"] for e in user.get("/events/search", params=params).json()]
    assert hit["id"] in found
    assert all(e["price"] == "50.00" and e["category"] == "sports" for e in user.get("/events/search", params=params).json())


@pytest.mark.parametrize("params", [
    {"min_price": 10, "max_price": 5}, {"date_from": "2030-01-02", "date_to": "2030-01-01"}, {"min_price": -1},
])
def test_invalid_search_ranges_are_rejected(user, params):
    assert user.get("/events/search", params=params).status_code == 422


@pytest.mark.parametrize("text", ["%", "_", "' OR 1=1 --"])
def test_search_text_is_treated_literally(user, new_event, text):
    event = new_event()
    assert event["id"] not in [e["id"] for e in user.get("/events/search", params={"name": text}).json()]


def test_event_with_bookings_cannot_be_deleted(admin, user, new_event):
    booked, empty = new_event(), new_event()
    user.post(f"/events/{booked['id']}/book", json={"tickets": 1})
    assert admin.delete(f"/events/{booked['id']}").status_code == 409
    assert admin.delete(f"/events/{empty['id']}").status_code == 204
    assert user.get(f"/events/{empty['id']}").status_code == 404


@pytest.mark.regression
def test_seat_count_too_large_for_the_database(admin, new_event, event_body):
    """BUG-01"""
    assert admin.post("/events", json=event_body(seats_available=2**31)).status_code == 422
    event = new_event(seats_available=5)
    assert admin.put(f"/events/{event['id']}", json={"seats_available": 2**31}).status_code == 422


@pytest.mark.regression
def test_adding_seats_past_the_limit(admin, new_event):
    """BUG-01"""
    event = new_event(seats_available=5)
    response = admin.put(f"/events/{event['id']}", json={"seats_available": 2**31 - 1})
    if response.status_code == 200:
        assert admin.post(f"/events/{event['id']}/add-seats", json={"seats": 1}).status_code in (409, 422)


@pytest.mark.regression
def test_null_character_is_rejected(admin, user, event_body):
    """BUG-02"""
    assert user.get("/events/search", params={"name": "a\x00b"}).status_code == 422
    assert admin.post("/events", json=event_body(name="a\x00b")).status_code == 422


@pytest.mark.regression
def test_event_id_too_large_is_not_a_server_error(user):
    """BUG-04"""
    assert user.get(f"/events/{10**30}").status_code in (404, 422)


@pytest.mark.regression
def test_date_that_overflows_utc_is_rejected(admin, event_body):
    """BUG-05"""
    assert admin.post("/events", json=event_body(starts_at="0001-01-01T00:00:00+05:30")).status_code == 422
