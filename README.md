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
- `OIDC_ENDPOINT`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, optional `OIDC_AUTHORIZATION_URL`, `OIDC_TOKEN_URL`, `OIDC_USERINFO_URL`, `OIDC_JWKS_URL`, `OIDC_ADMIN_GROUPS` — staff OIDC login
- `TWILIO_*` — optional SMS login
- `SENTRY_DSN` — optional error reporting

## Staff login

Staff sign in through Pocket ID at `https://auth.galaxybrain.co` via
`/login/oidc` (completion URI `/complete/oidc`). `/admin/login/` redirects there
when OIDC is configured and falls back to Django's local login for development
when it is not. Reader login stays on stagedoor.

Create a Pocket ID client for Cool Reader with redirect URIs:

- `http://localhost:8000/complete/oidc`
- `https://coolreader-staging.fly.dev/complete/oidc`
- `https://coolreader.app/complete/oidc`
- `https://coolreader.fly.dev/complete/oidc`

Request the `openid email profile groups` scopes. Then set these Fly secrets on
each app:

```sh
fly-org secrets set --app coolreader-staging \
  OIDC_CLIENT_ID=... \
  OIDC_CLIENT_SECRET=... \
  OIDC_ADMIN_GROUPS=admins
```

`OIDC_ENDPOINT` defaults to `https://auth.galaxybrain.co`; the discovery
endpoints can be overridden with `OIDC_AUTHORIZATION_URL`, `OIDC_TOKEN_URL`,
`OIDC_USERINFO_URL`, and `OIDC_JWKS_URL`. Existing accounts are matched by email
through social-app-django's `associate_by_email` pipeline step. Users whose
OIDC `groups` claim intersects `OIDC_ADMIN_GROUPS` (comma-separated, default
`admins`) are promoted to staff and superuser on login; other users log in
normally.

## Postmark setup

1. Add your inbound domain in Postmark and point its MX records at Postmark.
2. Create an inbound webhook pointing at `https://<your-host>/incoming` with Basic
   auth credentials matching `POSTMARK_WEBHOOK_USERNAME` / `POSTMARK_WEBHOOK_PASSWORD`.
3. Use the address local-part as the `EmailAddress.code` (for example
   `demo@inbound.example.com` maps to code `demo`). Plus addressing is supported,
   so `demo+anything@...` also maps to `demo`.

Attachments in the webhook payload are currently ignored; `TextBody` / `HtmlBody`
are stored.

## Deployment

Fly.io (org `galaxy-brain`), three environments:

| Environment | Fly app | Trigger |
| --- | --- | --- |
| Preview | `coolreader-pr-<number>` | A PR from this repo; the run pauses for approval in the `preview` environment. Closing the PR destroys the app |
| Staging | `coolreader-staging` | Push to `master`, or manual `Deploy Staging` dispatch |
| Production | `coolreader` | Manual `Deploy Production` dispatch, approved in the `production` environment |

The image is built from `Dockerfile`. Staging and production keep SQLite on the
`/data` volume; previews use ephemeral SQLite under `/tmp`, so preview data resets
on each deploy. Fly health-checks `/healthz`.

Production is served at `https://coolreader.app` and `https://www.coolreader.app`.
The Bunny DNS zone for `coolreader.app` holds the Fly A/AAAA records, and Fly
manages TLS certificates for both hostnames.

### One-time setup

1. Add the repository secret `FLY_ORG_API_TOKEN` (the galaxy-brain org token).
2. GitHub environments already exist: `preview`, `staging`, `production`.
   `preview` and `production` require reviewer approval; staging deploys
   automatically. Staging and production only allow `master`. Approve a pending
   preview from the workflow run's **Review deployments** button.
3. Set Fly secrets on each app:

   ```sh
   fly-org secrets set --app coolreader-staging \
     SECRET_KEY=... \
     POSTMARK_WEBHOOK_USERNAME=... \
     POSTMARK_WEBHOOK_PASSWORD=... \
     BUNNY_STORAGE_ZONE=... \
     BUNNY_STORAGE_API_KEY=... \
     BUNNY_CDN_HOSTNAME=...

   # repeat with --app coolreader for production
   ```

4. `BUNNY_CDN_HOSTNAME` sets the public static URL; the Fly `release_command` runs
   `sync_static_to_bunny` on every deploy. If Bunny is not configured it is skipped.
5. Point Postmark's inbound webhook at each environment:
   - staging: `https://coolreader-staging.fly.dev/incoming`
   - production: `https://coolreader.app/incoming`

   Use the same Basic auth credentials as the Fly secrets.

Staging and preview use the console email backend, so magic-link URLs appear in
`fly-org logs --app <app>`. Production uses SMTP via `EMAIL_HOST`,
`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `DEFAULT_FROM_EMAIL`.

## Conventions

- No JavaScript build step. Add behavior with HTMX attributes or small Alpine
  components; vendor any new library under `static/vendor/`.
- HTML views are normal Django class-based views. Return a partial when
  `HX-Request` is present.
- Never render stored email HTML directly. Use `emails.sanitize.sanitize_email_html`
  and the sandboxed `/email/<uuid>/html` endpoint.
