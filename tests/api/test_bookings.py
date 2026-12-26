from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from tests.conftest import in_days


@pytest.mark.smoke
def test_book_then_cancel_returns_the_seats(user, new_event):
    event = new_event(price="25.50", seats_available=5)
    booking = user.post(f"/events/{event['id']}/book", json={"tickets": 2}).json()
    assert booking["total_price"] == "51.00" and booking["status"] == "confirmed"
    assert user.seats(event["id"]) == 3
    assert [b["id"] for b in user.get("/bookings/me").json()] == [booking["id"]]
    assert user.post(f"/bookings/{booking['id']}/cancel").json()["status"] == "cancelled"
    assert user.seats(event["id"]) == 5


@pytest.mark.parametrize("tickets, status", [(1, 201), (5, 201), (0, 422), (6, 422), (-1, 422), (1.5, 422), ("2", 422), (None, 422)])
def test_ticket_count_boundaries(user, new_event, tickets, status):
    event = new_event(seats_available=5)
    assert user.post(f"/events/{event['id']}/book", json={"tickets": tickets}).status_code == status
    assert user.seats(event["id"]) == (5 - tickets if status == 201 else 5)


def test_unavailable_events_cannot_be_booked(user, new_event):
    sold_out, started = new_event(seats_available=0), new_event(starts_at=in_days(-1))
    assert user.post(f"/events/{sold_out['id']}/book", json={"tickets": 1}).status_code == 422
    assert user.post(f"/events/{started['id']}/book", json={"tickets": 1}).status_code == 409
    assert user.post("/events/999999999/book", json={"tickets": 1}).status_code == 404


def test_price_is_fixed_at_booking_time(admin, user, new_event):
    event = new_event(price="10.00")
    user.post(f"/events/{event['id']}/book", json={"tickets": 2})
    admin.put(f"/events/{event['id']}", json={"price": "99.00"})
    assert user.get("/bookings/me").json()[0]["total_price"] == "20.00"


def test_bookings_are_private(new_user, new_event):
    owner, other = new_user(), new_user()
    booking = owner.post(f"/events/{new_event()['id']}/book", json={"tickets": 1}).json()
    assert other.get("/bookings/me").json() == []
    assert other.post(f"/bookings/{booking['id']}/cancel").status_code == 403


def test_cannot_cancel_after_the_event_starts(admin, user, new_event):
    event = new_event()
    booking = user.post(f"/events/{event['id']}/book", json={"tickets": 1}).json()
    admin.put(f"/events/{event['id']}", json={"starts_at": in_days(-1)})
    assert user.post(f"/bookings/{booking['id']}/cancel").status_code == 409


def test_last_seats_are_never_oversold(new_user, new_event):
    event, users = new_event(seats_available=3), [new_user() for _ in range(4)]
    with ThreadPoolExecutor(12) as pool:
        statuses = list(pool.map(lambda n: users[n % 4].post(f"/events/{event['id']}/book", json={"tickets": 1}).status_code, range(12)))
    assert statuses.count(201) == 3 and set(statuses) == {201, 422}
    assert users[0].seats(event["id"]) == 0


def test_parallel_cancels_return_seats_once(user, new_event):
    event = new_event(seats_available=5)
    booking = user.post(f"/events/{event['id']}/book", json={"tickets": 2}).json()
    with ThreadPoolExecutor(6) as pool:
        statuses = list(pool.map(lambda _: user.post(f"/bookings/{booking['id']}/cancel").status_code, range(6)))
    assert sorted(statuses) == [200] + [409] * 5
    assert user.seats(event["id"]) == 5


@pytest.mark.regression
def test_total_too_large_for_the_database(user, new_event):
    """BUG-06"""
    event = new_event(price="99999999.99", seats_available=1000)
    response = user.post(f"/events/{event['id']}/book", json={"tickets": 1000})
    assert response.status_code == 422
    assert Decimal(user.seats(event["id"])) == 1000
