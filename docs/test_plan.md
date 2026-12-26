# Test plan: Event Ticket Booking

## Scope

The REST API and web app: accounts, event management, search, booking and cancellation.

Not covered: payments (the app has none), load testing, and browsers other than Chrome/Chromium.

## Approach by risk

| Risk | Why it matters | How it is tested |
|---|---|---|
| Overselling seats | Customers arrive without a seat | 12 parallel requests for 3 seats |
| Seats returned twice | Stock becomes wrong | 6 parallel cancels of one booking |
| Users reaching admin actions or other people's bookings | Security and privacy | Role, ownership and forged-token checks |
| Wrong amount charged | Money | Totals, price changes after booking, very large totals |
| Bad input crashing the server | Reliability | Boundary values and values the database cannot store |
| Core journey broken in the browser | Nobody can book | Register, book and cancel as a real user would |

## Techniques

- **Boundary values:** ticket counts 0, 1, 5 and 6 when 5 seats are left; password lengths 7, 8, 128 and 129.
- **Equivalence classes:** negative, fractional, text and missing values.
- **State changes:** upcoming to started, confirmed to cancelled.
- **Concurrency:** parallel requests for the same seats and booking.
- **Error guessing:** null characters, oversized numbers and dates that overflow. This found most of the bugs.

## Entry and exit

Start when the app is running with seed data and the smoke tests pass. Finish when every test passes and no high-severity bug is open.
