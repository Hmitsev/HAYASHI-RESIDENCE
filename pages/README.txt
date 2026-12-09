HAYASHI RESIDENCE - CMS UPDATE

1. Run Hayashi_CMS_Neon.sql once in the hotel Neon database SQL editor.
2. In the existing GitHub repository, replace:
   app.py
   pages/05_Information.py
   pages/06_Admin.py (only if this is the path of the existing admin page)
3. Add to the repository root:
   hotel_content.py
   hotel_cms_admin.py
4. Keep the existing database/db.py, translations.py, other pages, requirements.txt and assets unchanged.
5. Deploy, log in to Admin, select 'Управление на съдържанието', publish a test section and check the Information page in BG and EN.
6. Existing operational, minibar and finance functions were retained. The new service toggles control home-page visibility and information-page access; they do NOT yet enforce every service's request submission backend. Do not treat disabled as full access control until other service modules are updated.
7. Promotions may include images up to 2 MB; image data is stored in Neon. URL buttons are external https links, not internal booking workflows.
8. The existing Admin password implementation was preserved, not redesigned. Before public production deployment, replace hard-coded password with secure authentication and role authorization.
9. No live Neon connection or end-to-end deployment was available for testing; Python syntax checks were performed.
