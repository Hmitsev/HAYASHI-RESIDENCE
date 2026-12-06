HAYASHI SPA CALENDAR - initial build

IMPORTANT: The supplied app (24).py is a Self-Service Garage application, not the hotel app. It was used as a conceptual reference only. Do NOT replace your hotel app.py with it.

1. Back up the HAYASHI Neon database.
2. Execute HAYASHI_spa_calendar.sql in the Hayashi Neon SQL Editor.
3. Add spa_calendar.py to the GitHub repository ROOT next to hotel app.py.
4. Replace pages/02_SPA.py with the version in this package.
5. Do not modify other pages until the first test is complete.

Massage:
- Catalog comes from spa_service_catalog, NOT guessed or fabricated prices.
- The external SHIMA booking site did not expose a verifiable list in this session.
- You must populate the catalog with verified massage names, durations and prices.
- Calendar defaults to 09:00-19:00, starts every 30 minutes; one treatment resource.
- Concurrent overlapping bookings are blocked at database level.
- New bookings also insert a spa_requests row for existing Reception and SPA views.
- Existing staff status changes do NOT yet synchronize spa_appointments.status.

Relax:
- Date-only booking, no time. Stored in relax_day_reservations.
- Existing Reception/SPA panels do NOT yet display relax_day_reservations.

Not tested against live Neon or Render. Verify before real guest bookings.
