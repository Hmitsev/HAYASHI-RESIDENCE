HAYASHI: complimentary Room Service + read/acknowledge reception notifications

1. Back up the Hayashi Neon database.
2. Run HAYASHI_gift_limits.sql after the prior meal compliment migration.
   It adds default caps of 1 per stay/day for demo breakfast ID 1 and demo
   dinner ID 2. The BEFORE INSERT database trigger enforces caps atomically.
3. Replace pages/01_Room_Service.py and pages/04_Reception1.py.
4. Replace ROOT/hotel_alerts.py next to app.py. Do not place in pages.
5. Do not change app.py, Kitchen, Admin, or the order-creation query helper.
6. Commit and test with a NEW ACTIVE stay, not the checked-out room 204.

The Send Order button is enabled for a nonempty cart in an active stay,
including when every item is complimentary and payable amount is zero.
If a room has no active stay, ordering remains disabled to prevent attaching
an order to the previous guest. Reception must open the next stay.

Meal-gift mode shows only the configured demo gift items. No gift: regular
menu and regular prices. A whole-stay Room Service gift retains its current
unrestricted behavior until a separate per-item allowance policy is defined.

The new bell has an explicit 'Read' button per notification. Reading updates
resolved_at and removes the notification from the unread list; other panels
keep their own unread events. The old status-based animated bell in Reception
is suppressed, but counts in section labels remain.

NOT runtime tested against live Neon or Render. Verify database trigger order,
complimentary item flags and kitchen delivery before real guests.
