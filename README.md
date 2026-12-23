# Cool Reader

A calm little email reader. Inbound mail is delivered by Postmark to a webhook,
stored in Postgres, and read in a server-rendered browser UI. Static assets are
served from Bunny Storage/CDN.

## Stack

- Django 5.2 LTS on Python 3.12
- [django-stagedoor](https://pypi.org/project/django-stagedoor/) for passwordless email/SMS login
- HTMX + Alpine.js for interactivity, vendored under `static/vendor/` (no Node build)
- `nh3` for sanitizing email HTML
- `uv` for dependency management

## How it works

1. Postmark receives mail for your inbound domain and POSTs a JSON payload to
   `/incoming`. The view checks HTTP Basic credentials and stores an
   `EmailMessage` linked to the matching `EmailAddress`.
2. The inbox (`/`) lists only the signed-in user's messages. Search, pagination,
   detail loading, and read/unread toggles are HTMX requests; the list refreshes
   every 30 seconds while the tab is visible.
3. Message bodies are sanitized server-side and served from `/email/<uuid>/html`
   inside a sandboxed iframe with a restrictive CSP.
4. `collectstatic` output is uploaded to Bunny Storage and served through a
   Bunny pull zone.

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

Import real messages without Postmark:

```sh
uv run python manage.py load_eml path/to/message.eml --code demo --username demo
```

## Static assets on Bunny

```sh
uv run python manage.py collectstatic --noinput
uv run python manage.py sync_static_to_bunny
```

Set `BUNNY_CDN_HOSTNAME` to the pull zone hostname so `{% static %}` URLs point at
the CDN. Without it, Django serves local static files as usual.

## Tests and lint

```sh
uv run pytest -q
uv run ruff check .
uv run python manage.py check
```

## Configuration

All settings are environment-driven; see `.env.sample`. Notable variables:

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`
- `POSTMARK_WEBHOOK_USERNAME`, `POSTMARK_WEBHOOK_PASSWORD` — HTTP Basic credentials for `/incoming`
- `BUNNY_STORAGE_ZONE`, `BUNNY_STORAGE_API_KEY`, `BUNNY_STORAGE_HOST`, `BUNNY_CDN_HOSTNAME`
- `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_ADMIN_EMAILS`, `OIDC_ADMIN_GROUPS` — Pocket ID admin access
- `TWILIO_*` — optional SMS login
- `SENTRY_DSN` — optional error reporting

## Admin access

`/admin/` is protected by Pocket ID at `https://auth.galaxybrain.co`; Django's
password login is disabled. Reader login stays on stagedoor.

Create a Pocket ID client for Cool Reader with redirect URIs:

- `http://localhost:8000/social/complete/oidc/`
- `https://coolreader-staging.fly.dev/social/complete/oidc/`
- `https://coolreader.fly.dev/social/complete/oidc/`

Request the `openid email profile groups` scopes. Then set these Fly secrets on
each app:

```sh
fly-org secrets set --app coolreader-staging \
  OIDC_CLIENT_ID=... \
  OIDC_CLIENT_SECRET=... \
  OIDC_ADMIN_GROUPS=galaxybrain-admins
```

Use `OIDC_ADMIN_EMAILS` (comma-separated) instead of or in addition to the group.
Admins are promoted to staff/superuser on first OIDC login and get unusable
passwords, so there are no app passwords to manage. If the OIDC client is not
configured, admin falls back to Django's local login for development.

## Postmark setup

1. Add your inbound domain in Postmark and point its MX records at Postmark.
2. Create an inbound webhook pointing at `https://<your-host>/incoming` with Basic
   auth credentials matching `POSTMARK_WEBHOOK_USERNAME` / `POSTMARK_WEBHOOK_PASSWORD`.
3. Use the address local-part as the `EmailAddress.code` (for example
   `demo@inbound.example.com` maps to code `demo`). Plus addressing is supported,
   so `demo+anything@...` also maps to `demo`.

Attachments in the webhook payload are currently ignored; `TextBody` / `HtmlBody`
are stored.

## Conventions

- No JavaScript build step. Add behavior with HTMX attributes or small Alpine
  components; vendor any new library under `static/vendor/`.
- HTML views are normal Django class-based views. Return a partial when
  `HX-Request` is present.
- Never render stored email HTML directly. Use `emails.sanitize.sanitize_email_html`
  and the sandboxed `/email/<uuid>/html` endpoint.
