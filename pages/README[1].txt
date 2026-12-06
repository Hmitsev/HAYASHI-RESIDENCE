HAYASHI RESIDENCE - targeted UI and minibar update

BEFORE GITHUB:
1. Back up the separate Hayashi Neon database.
2. Run HAYASHI_minibar_restock.sql in its Neon SQL Editor. It creates the
   minibar_restock_tasks table and an index. Do not rerun earlier schema scripts.
3. Confirm hotel_stays, minibar_inventory, stay_compliments and
   stay_room_service_policy already exist from the previous guest-stays setup.
4. Replace ONLY these files in GitHub pages/:
   02_SPA.py, 04_Reception1.py, 01_Room_Service.py, 06_Admin.py
5. Commit and wait for Render deployment. Test with room 101 first.

Changes:
- SPA client fitness: one date picker, no hour or free-text request; only
  included complimentary dates can be booked.
- Reception: SPA navigation button hidden; minibar stock editor behind checkbox.
- Room Service: minibar inventory expander and complimentary price display.
- Admin: minibar tasks and financial minibar entries.
- Restocking is a two-step safety flow: Assign to staff creates task;
  Confirm actual restock increases inventory. This prevents false stock counts.

Important:
- This package has passed Python syntax checks but not live Neon/Render tests.
- SPA paid massage booking remains unchanged; SPA complimentary billing rules
  still need confirmation.
- Room Service complimentary charges rely on the existing Neon order snapshot
  trigger from HAYASHI_guest_stays.sql. Verify the trigger is installed.
- This package does not edit Kitchen, main app.py, or staff SPA.
- Minibar unit prices remain as configured by Reception. Zero is not an assumed price.
