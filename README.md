# Cool Reader

A calm little email reader. Inbound mail is delivered by AWS SES to S3, announced
over SNS, ingested by Django, and read in a server-rendered browser UI.

## Stack

- Django 5.2 LTS on Python 3.12
- [django-stagedoor](https://pypi.org/project/django-stagedoor/) for passwordless email/SMS login
- HTMX + Alpine.js for interactivity, vendored under `static/vendor/` (no Node build)
- `nh3` for sanitizing email HTML
- `uv` for dependency management

## How it works

1. SES receives mail for an address and writes the raw message to S3.
2. An SNS notification hits `POST /incoming`, which downloads the object and stores
   an `EmailMessage` linked to the matching `EmailAddress`.
3. The inbox (`/`) lists only the signed-in user's messages. Search, pagination,
   detail loading, and read/unread toggles are HTMX requests; the list refreshes
   every 30 seconds while the tab is visible.
4. Message bodies are sanitized server-side and served from `/email/<uuid>/html`
   inside a sandboxed iframe with a restrictive CSP.

## Local setup

```sh
uv sync
cp .env.sample .env        # optional; defaults are dev-friendly
uv run python manage.py migrate
uv run python manage.py seed_emails
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Log in with any email address: stagedoor prints the
login link to the console. The seeded demo user is `demo`, with inbox address code
`demo`.

Import real messages without AWS:

```sh
uv run python manage.py load_eml path/to/message.eml --code demo --username demo
```

## Tests and lint

```sh
uv run pytest -q
uv run ruff check .
uv run python manage.py check
```

## Configuration

All settings are environment-driven; see `.env.sample`. Notable variables:

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`
- `AWS_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_REGION_NAME`
- `SNS_WEBHOOK_SECRET` — required header (`X-Webhook-Secret`) for `/incoming` outside DEBUG
- `TWILIO_*` — optional SMS login
- `SENTRY_DSN` — optional error reporting

## Conventions

- No JavaScript build step. Add behavior with HTMX attributes or small Alpine
  components; vendor any new library under `static/vendor/`.
- HTML views are normal Django class-based views. Return a partial when
  `HX-Request` is present.
- Never render stored email HTML directly. Use `emails.sanitize.sanitize_email_html`
  and the sandboxed `/email/<uuid>/html` endpoint.
