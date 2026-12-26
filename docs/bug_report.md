# Bug report

Found on 26 December 2026 while testing Event Ticket Booking against PostgreSQL 17. All six are fixed, and each has a regression test here and in the app.

| ID | Severity | Summary | Before | After |
|---|---|---|---|---|
| BUG-01 | High | Seat count above 2,147,483,647 | 500 | 422 |
| BUG-02 | High | Null character in search or event text | 500 | 422 |
| BUG-03 | Medium | Name made only of spaces can register | 201, blank name saved | 422 |
| BUG-04 | Medium | Very large event ID in the URL | 500 | 422 |
| BUG-05 | Medium | Event date that overflows when converted to UTC | 500 | 422 |
| BUG-06 | High | Booking total larger than the database column | 500 | 422, seats unchanged |

## BUG-02 in full

**Precondition:** logged in as any user.

**Steps**
1. Send `GET /api/events/search?name=a%00b`.

**Expected:** 422 with a message about the invalid value.

**Actual:** 500 Internal Server Error. The log shows `PostgreSQL text fields cannot contain NUL (0x00) bytes`.

**Impact:** any logged-in user can trigger server errors at will, which hides real problems in the logs.

**Cause:** text was length-checked but not checked for characters PostgreSQL cannot store.

**Fix:** one shared `Text` type in `schemas.py` rejects null characters and trims spaces, which also fixes BUG-03.

## Reproducing the others

| ID | Request | Body |
|---|---|---|
| BUG-01 | `POST /api/events` as admin | `"seats_available": 2147483648` |
| BUG-03 | `POST /api/auth/register` | `"name": "   "` |
| BUG-04 | `GET /api/events/1000000000000000000000000000000` | none |
| BUG-05 | `POST /api/events` as admin | `"starts_at": "0001-01-01T00:00:00+05:30"` |
| BUG-06 | `POST /api/events/{id}/book`, event price 99999999.99 | `"tickets": 1000` |

## Open risk, not a code bug

Anyone who registers with an address in `ADMIN_EMAILS` before its owner becomes an admin, because the app does not verify email addresses. Register those accounts before going live, or add verification.
