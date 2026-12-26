# Ticketing QA

Automated API and browser tests for the [Event Ticket Booking](https://github.com/nikpomp/event-ticket-booking) app, with a test plan, test cases and a bug report.

**Stack:** Python, pytest, Playwright, HTTPX, PostgreSQL, GitHub Actions

## Results

- **72 automated tests:** 59 API and 13 browser.
- **6 bugs found and fixed.** Five made the server return a 500 error.
- Overselling is tested with 12 parallel requests for 3 seats.

| Document | What it holds |
|---|---|
| [Test plan](docs/test_plan.md) | Scope, risks and techniques |
| [Test cases](docs/test_cases.csv) | 18 key cases with steps and expected results |
| [Bug report](docs/bug_report.md) | Severity, steps, cause and fix |

## Design

- Page objects in `tests/ui/pages.py` keep screen details out of the tests.
- Each test creates its own users and events, so tests can run in any order.
- Elements are found by role and label, as a screen reader would, not by CSS class.
- A failed browser test saves a screenshot in `artifacts/`.

## Run it

Start the ticket app with its seed data, then:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium        # or set BROWSER_CHANNEL=chrome to use your own Chrome
python -m pytest -m smoke          # quick check
python -m pytest                   # everything
```

Set `API_URL` and `UI_URL` if the app is not on ports 8000 and 5173. Run this against a test database only, because it creates users and events.
