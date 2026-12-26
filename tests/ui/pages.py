"""Page objects: the tests say what a user does, these know where things are on screen."""
from playwright.sync_api import Locator, Page, expect

from tests.conftest import UI_URL


class App:
    def __init__(self, page: Page):
        self.page = page

    def button(self, name: str) -> Locator:
        return self.page.get_by_role("button", name=name, exact=True)

    def ticket(self, event_name: str) -> Locator:
        return self.page.get_by_role("article", name=event_name, exact=True)

    def dialog(self) -> Locator:
        return self.page.get_by_role("dialog")

    def expect_message(self, text: str) -> None:
        expect(self.page.get_by_role("status")).to_contain_text(text)

    def open(self, path: str = "/") -> None:
        self.page.goto(UI_URL + path)

    def log_in(self, email: str, password: str) -> None:
        self.open("/login")
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.button("Log in").click()

    def register(self, name: str, email: str, password: str) -> None:
        self.open("/register")
        self.page.get_by_label("Name").fill(name)
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.button("Create account").click()

    def search(self, name: str) -> None:
        self.page.get_by_label("Event name").fill(name)

    def start_booking(self, event_name: str) -> Locator:
        self.button(f"Book {event_name}").click()
        return self.dialog()
