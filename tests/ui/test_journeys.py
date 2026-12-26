from uuid import uuid4

import pytest
from playwright.sync_api import expect

from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, PASSWORD


@pytest.mark.smoke
def test_new_user_registers_books_and_cancels(app, new_event, anonymous):
    event = new_event(price="25.50", seats_available=5)
    app.register("Asha", f"ui-{uuid4().hex[:12]}@example.com", PASSWORD)
    app.search(event["name"])
    dialog = app.start_booking(event["name"])
    dialog.get_by_label("Number of tickets").fill("2")
    expect(dialog).to_contain_text("51.00")
    dialog.get_by_role("button", name="Confirm booking").click()
    app.expect_message("Booked 2 tickets")
    expect(app.ticket(event["name"])).to_contain_text("3 seats left")

    app.page.get_by_role("link", name="My bookings").click()
    expect(app.ticket(event["name"])).to_contain_text("Confirmed")
    app.button(f"Cancel booking for {event['name']}").click()
    app.button("Cancel booking").click()
    app.expect_message("Booking cancelled")
    expect(app.ticket(event["name"])).to_contain_text("Cancelled")


def test_wrong_password_shows_an_error(app, user):
    app.log_in(user.email, "wrong-pass")
    expect(app.page.get_by_role("alert")).to_have_text("Invalid email or password")


@pytest.mark.parametrize("value", ["0", "6", "1.5", ""])
def test_invalid_ticket_counts_cannot_be_submitted(signed_in, new_event, value):
    event = new_event(seats_available=5)
    signed_in.search(event["name"])
    dialog = signed_in.start_booking(event["name"])
    dialog.get_by_label("Number of tickets").fill(value)
    expect(dialog.get_by_role("alert")).to_contain_text("whole number from 1 to 5")
    expect(dialog.get_by_role("button", name="Confirm booking")).to_be_disabled()


def test_seats_sold_while_the_dialog_is_open(signed_in, new_user, new_event):
    event = new_event(seats_available=1)
    signed_in.search(event["name"])
    dialog = signed_in.start_booking(event["name"])
    assert new_user().post(f"/events/{event['id']}/book", json={"tickets": 1}).status_code == 201
    dialog.get_by_role("button", name="Confirm booking").click()
    expect(dialog.get_by_role("alert")).to_contain_text("sold out")


def test_sold_out_event_cannot_be_booked(signed_in, new_event):
    event = new_event(seats_available=0)
    signed_in.search(event["name"])
    expect(signed_in.button(f"Book {event['name']}")).to_be_disabled()


def test_pages_are_protected(app, user):
    app.open("/bookings")
    expect(app.button("Log in")).to_be_visible()
    app.log_in(user.email, PASSWORD)
    expect(app.page.get_by_role("link", name="My bookings")).to_be_visible()
    expect(app.page.get_by_role("link", name="Manage events")).to_have_count(0)
    app.open("/admin")
    expect(app.button("Add event")).to_have_count(0)


def test_session_survives_reload_and_ends_on_logout(signed_in):
    signed_in.page.reload()
    signed_in.button("Log out").click()
    signed_in.open("/bookings")
    expect(signed_in.button("Log in")).to_be_visible()


def test_admin_adds_edits_and_deletes_an_event(app):
    tag = uuid4().hex[:8]
    app.log_in(ADMIN_EMAIL, ADMIN_PASSWORD)
    app.page.get_by_role("link", name="Manage events").click()
    app.button("Add event").click()
    form = app.dialog()
    for label, value in {"Event code": f"UI-{tag}", "Name": f"UI event {tag}", "Venue": "Hall", "Date and time": "2030-05-01T19:30",
                         "Ticket price": "12.50", "Seats available": "10"}.items():
        form.get_by_label(label).fill(value)
    form.get_by_role("button", name="Add event").click()
    app.expect_message("Event added")

    app.button(f"Edit UI event {tag}").click()
    app.dialog().get_by_label("Venue").fill("Bigger Hall")
    app.button("Save changes").click()
    expect(app.ticket(f"UI event {tag}")).to_contain_text("Bigger Hall")

    app.button(f"Delete UI event {tag}").click()
    app.button("Delete event").click()
    expect(app.ticket(f"UI event {tag}")).to_have_count(0)


def test_dialog_works_with_the_keyboard(signed_in, new_event):
    event = new_event()
    signed_in.search(event["name"])
    dialog = signed_in.start_booking(event["name"])
    expect(dialog.get_by_label("Number of tickets")).to_be_focused()
    signed_in.page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(signed_in.button(f"Book {event['name']}")).to_be_focused()


@pytest.mark.parametrize("app", [{"viewport": {"width": 360, "height": 740}}], indirect=True, ids=["phone"])
def test_no_sideways_scrolling_on_a_phone(signed_in, new_event):
    event = new_event(name=f"A long event name to wrap {uuid4().hex[:6]}")
    signed_in.search(event["name"])
    expect(signed_in.ticket(event["name"])).to_be_visible()
    assert signed_in.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
