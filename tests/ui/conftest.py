import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.conftest import PASSWORD
from tests.ui.pages import App

expect.set_options(timeout=5000)
ARTIFACTS = Path("artifacts")


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        # BROWSER_CHANNEL=chrome uses an installed Chrome instead of Playwright's Chromium.
        browser = p.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL") or None,
                                    headless=os.environ.get("HEADED") != "1")
        yield browser
        browser.close()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call":
        item.failed = report.failed
    return report


@pytest.fixture
def app(browser, request):
    options = getattr(request, "param", {})
    context = browser.new_context(**options)
    page = context.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield App(page)
    if getattr(request.node, "failed", False):
        ARTIFACTS.mkdir(exist_ok=True)
        page.screenshot(path=ARTIFACTS / f"{re.sub(r'[^A-Za-z0-9_-]+', '_', request.node.name)}.png", full_page=True)
    context.close()
    assert not errors, f"JavaScript errors: {errors}"


@pytest.fixture
def signed_in(app, user):
    app.log_in(user.email, PASSWORD)
    expect(app.button("Log out")).to_be_visible()
    return app
