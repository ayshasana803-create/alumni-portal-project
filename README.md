# Alumni Portal (Django + SQLite)
    python -m venv venv && source venv/bin/activate    # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
Open http://127.0.0.1:8000. A staff login opens Admin Verification.
Post events, careers, sponsorships etc. at /django-admin/ (Activities).
Passwords: on Accept, a one-time setup link (valid 3 days) is emailed (printed in the console by default) and shown to the admin.
Tests: python manage.py test portal
Production: set DEBUG=0, ALLOWED_HOSTS, SMTP email, and serve static/media through the web server.
