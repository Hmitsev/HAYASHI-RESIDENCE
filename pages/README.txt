HAYASHI RESIDENCE - compliments and minibar update

Deployment order:
1. Backup the Hayashi Neon database.
2. Run HAYASHI_phase2.sql in the HAYASHI Neon SQL Editor (requires prior guest-stays and SPA migrations).
3. Upload hotel_extras.py into GitHub repository ROOT next to app.py.
4. Replace pages/01_Room_Service.py, pages/02_SPA.py, pages/04_Reception1.py,
   pages/06_Admin.py. Do not replace main app.py, Kitchen or SPA staff.
5. Deploy to Render and test with a non-production room/stay.

Implemented:
- Reception: Breakfast and Dinner compliments by date. Old minibar inventory editor removed.
- Admin: configurable minibar product catalog and per-stay room stock/price.
- Room Service: choose minibar product, quantity, explicit confirmation, then direct room bill charge.
- SPA client: Relax €40/day and Fitness €10/day when not included; complimentary dates
  appear automatically on opening the guest page, with zero charge on selected included days.
- Massage prices and reservations unchanged. No massage complimentary entitlement.

Financial safety:
- Minibar purchase locks room stay and product stock, decrements stock and inserts
  a room charge atomically. Price is snapshotted at purchase.
- Day visit locks stay, snapshots gift eligibility and price, and inserts charge atomically.
- The legacy minibar_inventory is no longer synced into new charges by Reception;
  previous historical charges remain. New minibar data lives in hotel_minibar_* tables.
- Admin catalog prices initially default to 0 (unknown). Configure prices before guest use;
  minibar checkout rejects zero-priced products.
- New stays automatically receive default minibar inventory via database trigger.

Known limitations / checks:
- No live Neon/Render end-to-end test performed.
- Room Service compliment for meals is independent of Breakfast/Dinner flags;
  the new meal flags record entitlements but do not yet discount restaurant orders.
- Relax/Fitness price assumes one person per room/day booking; number of guests
  is not yet configurable.
- Existing SPA staff panel uses relax_day_reservations and fitness_day_reservations;
  test that it displays the new bookings correctly.
- Checkout and older posted charges require special regression testing.
