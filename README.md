## Week 1: Uptime and SSL checks

Setup:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run:
```
python -m monitor.cli https://example.com https://python.org
```

## Week 2: Storage, scheduler and tests

Run checks every 5 minutes and store results in SQLite (`monitor.db`):
```
python -m monitor.scheduler https://example.com https://python.org --minutes 5
```

Run the tests:
```
python -m pytest -v
```

## Week 3: Broken link crawler

Start the test site (planted broken links) in one terminal:
```
python -m http.server 8000 --directory tests/testsite
```

Crawl it from another terminal:
```
python -m monitor.crawler http://localhost:8000/index.html --delay 0.2
```

Options: `--depth` (default 2), `--max-pages` (default 20), `--delay` seconds between requests (default 1.0).
The crawler obeys robots.txt, sends a clear User-Agent, and uses HEAD first, then GET if HEAD is not supported.
Only crawl sites you own or have permission to test.

## Week 4: SEO checks

Start the SEO test site in one terminal:
```
python -m http.server 8001 --directory tests/seosite
```

Run the audit from another terminal:
```
python -m monitor.seo http://localhost:8001/index.html --delay 0.2
```

Each page is scored out of 100: title (25), meta description (25), one H1 (20), canonical link (15), image alt text (15).
Site score = 80% of the average page score + 10 for sitemap.xml + 10 for robots.txt.
Only audit sites you own or have permission to test.

## Week 5: Django app

Set up the database and an admin login:
```
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Add sites at http://127.0.0.1:8000/admin/ (Sites), then run the checks:
```
python manage.py run_checks            # run once
python manage.py run_checks --every 5  # repeat every 5 minutes
```
Results appear in the admin under Results. Run the Django tests with `python manage.py test`.
Settings come from environment variables (see `.env.example`); never commit a real `.env`.

## Week 6: Dashboard

Create synthetic demo data (10 fake sites, 30 days of history) and open the dashboard:
```
python manage.py seed_demo_data
python manage.py runserver
```
Dashboard: http://127.0.0.1:8000/  (uptime %, latency chart, SSL expiry list). Click a site for its history page.
Remove the demo data before running real checks: `python manage.py seed_demo_data --clear`

## Week 7: Alerts and weekly reports

Alerts use hysteresis: an alert email after 2 failed checks in a row, then one recovery email, so a single blip is quiet.
Add alert contacts per site at http://127.0.0.1:8000/sites/<id>/settings/ (staff login required).
Emails are printed in the terminal during development (console email backend).

Simulate an outage (one alert, one recovery):
```
python manage.py simulate_outage
python manage.py simulate_outage --clear
```
Send the weekly HTML report (run it once a week, for example with a scheduled task):
```
python manage.py send_weekly_report
python manage.py send_weekly_report --preview   # also saves report_preview.html
```
## Week 8: Docker, CI and deployment

Build and start the complete application:
```bash
docker compose up --build
```

Open the dashboard:
```
http://127.0.0.1:8000/
```

Run the tests:
```bash
docker compose exec web python manage.py test
```

Check running containers:
```bash
docker compose ps
```

View application logs:
```bash
docker compose logs -f
```

Stop the application:
```bash
docker compose down
```

The application runs using Docker Compose with PostgreSQL, Django web application and a background worker. Database migrations run automatically, and the worker performs scheduled website checks every 5 minutes.

Configuration comes from environment variables (see `.env.example`); never commit a real `.env`.
