# EVE WATCH

A self-hosted web dashboard for managing EVE Online characters and browsing in-game data. Built with Django, HTMX, and Tailwind CSS.

**Live demo:** https://dashboard.evegear.space/
**Repository:** https://github.com/quagtus/eve-watch

## Screenshots

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="Dashboard view" width="800">
</p>

<p align="center">
  <img src="docs/screenshots/character.png" alt="Character detail" width="400">
  <img src="docs/screenshots/planner.png" alt="Skill planner" width="400">
</p>

<!--
  Drop PNG/JPG files into docs/screenshots/ matching the filenames above.
  Suggested shots: dashboard, character detail page, skill planner,
  item browser, fitting view. Keep each under ~400 KB.
-->

## Features

- **Dashboard** - Character overview cards organized into groups, with skill queue, wallet, and clone status
- **Item Browser** - Browse all EVE Online items by market groups or skill categories with full detail views
- **Skill Planner** - Drag-and-drop skill plan builder with prerequisite awareness, training time estimates, and multi-character binding
- **In-Game Mail** - Read, compose, and delete EVE mail with character search autocomplete for recipients
- **Planetary Interaction** - Colony overview with extractor expiry tracking
- **Notifications** - Alerts for expiring extractors, contract status changes, empty skill queues, and missing learning implants (via ntfy.sh)
- **Multi-Character** - Add and switch between multiple EVE characters with SSO authentication
- **Themes** - 5 faction-inspired color schemes (Caldari, Stellar, Amarr, Gallente, Minmatar)

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose V2
- Python 3.12+ (only if running without Docker)

## Quick Start

```bash
git clone https://github.com/quagtus/eve-watch.git
cd eve-watch
chmod +x first_run.sh
./first_run.sh
```

The script will:
1. Ask for configuration (port, ESI credentials, import settings)
2. Generate a `.env` file
3. Build and start Docker containers (includes Tailwind CSS build)
4. Run database migrations
5. Optionally import EVE reference data (~51,000 items, takes 10-20 min)

Once complete, open **http://localhost:8000/** (or your configured port).

## Manual Setup

### With Docker

```bash
# 1. Configure environment
cp .env.example .env
# Edit .env with your settings (at minimum, change SECRET_KEY)

# 2. Build and start
docker compose up -d

# 3. Run migrations
docker compose run --rm web python manage.py migrate

# 4. Import EVE reference data
docker compose run --rm web python manage.py import_eve_ref
```

### Without Docker (local development)

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements/local.txt

# 2. Configure environment
cp .env.example .env
# Edit .env - for local dev without PostgreSQL/Redis:
#   DATABASE_URL=sqlite:///db.sqlite3
#   REDIS_URL=redis://localhost:6379/0

# 3. Build Tailwind CSS
# Download the standalone CLI (no Node.js required):
curl -sL https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.17/tailwindcss-linux-x64 -o tailwindcss
chmod +x tailwindcss
make css

# 4. Run migrations
python manage.py migrate

# 5. Import reference data
python manage.py import_eve_ref

# 6. Start dev server
python manage.py runserver
```

To auto-rebuild CSS when editing templates, run `make css-watch` in a separate terminal.

## Production Deployment

The easiest path is the interactive script, which prompts for the domain, ESI
credentials, and database password, then brings up the full stack (web + DB +
Redis + Celery + Caddy with automatic Let's Encrypt TLS):

```bash
./first_run.sh --production
```

Prerequisites:

- DNS A/AAAA record for your domain pointing at the host
- Ports 80 and 443 open
- ESI application registered at https://developers.eveonline.com/ with the
  callback URL `https://YOUR_DOMAIN/sso/callback/`

Manual variant:

```bash
cp .env.example .env
# Fill in SECRET_KEY, POSTGRES_PASSWORD, DOMAIN, ACME_EMAIL,
# ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, ESI_* and set LOCAL_MODE=False.

docker compose -f docker-compose.production.yml up -d --build
docker compose -f docker-compose.production.yml exec web python manage.py import_eve_ref
```

The production stack runs Gunicorn behind Caddy, enforces SSL redirect, HSTS,
and secure cookies, and runs as a non-root user inside the container. Database
migrations run automatically via a one-shot `migrate` service that the
long-running services depend on.

## Management Commands

```bash
# Import everything (recommended for first run)
docker compose run --rm web python manage.py import_eve_ref

# Import a specific resource only
docker compose run --rm web python manage.py import_eve_ref --resource types

# Use more parallel threads for faster imports
docker compose run --rm web python manage.py import_eve_ref --workers 30
```

Available resources: `units`, `categories`, `groups`, `market_groups`, `meta_groups`, `dogma_attributes`, `dogma_effects`, `types`, `skills`

The import is idempotent - running it again updates existing data.

## Configuration

All configuration is done via environment variables in the `.env` file. See `.env.example` for all options.

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | (required) | Django secret key |
| `ALLOWED_HOSTS` | (required) | Comma-separated host list (e.g. `eve.example.com`) |
| `CSRF_TRUSTED_ORIGINS` | `[]` | Trusted origins for CSRF (scheme + host) |
| `LOCAL_MODE` | `True` (local only) | Bypass auth for single-user self-hosted dev; ignored under production settings |
| `WEB_PORT` | `8000` | Host port mapping for the dev compose |
| `DATABASE_URL` | `postgres://postgres:postgres@db:5432/eve_dashboard` | Database connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `EVE_REF_IMPORT_WORKERS` | `20` | Parallel threads for API import |
| `ESI_CLIENT_ID` | (empty) | EVE SSO application client ID |
| `ESI_SECRET_KEY` | (empty) | EVE SSO application secret key |
| `ESI_CALLBACK_URL` | `http://localhost:8000/sso/callback/` | EVE SSO callback URL |
| `JANICE_API_KEY` | (empty) | Janice market pricing API key |
| `DOMAIN` | (production only) | Public domain Caddy obtains a cert for |
| `ACME_EMAIL` | (production only) | Email for Let's Encrypt expiry notices |
| `SECURE_HSTS_SECONDS` | `300` | HSTS max-age; raise to `31536000` after HTTPS is verified |
| `SECURE_SSL_REDIRECT` | `True` | Redirect HTTP to HTTPS (disable only when running without a reverse proxy) |
| `CONN_MAX_AGE` | `60` | Persistent DB connection lifetime (seconds) |

### ESI Setup (for character features)

Character-related features require ESI (EVE Swagger Interface) OAuth credentials:

1. Go to https://developers.eveonline.com/
2. Create a new application
3. Set the callback URL to `http://localhost:8000/sso/callback/` (adjust port if needed)
4. Select all the scopes listed below
5. Copy the Client ID and Secret Key into your `.env`

**Required ESI scopes:**

| Scope | Feature |
|-------|---------|
| `esi-skills.read_skills.v1` | Character skills |
| `esi-skills.read_skillqueue.v1` | Skill queue |
| `esi-assets.read_assets.v1` | Character assets |
| `esi-wallet.read_character_wallet.v1` | Wallet |
| `esi-markets.read_character_orders.v1` | Market orders |
| `esi-industry.read_character_jobs.v1` | Industry jobs |
| `esi-contracts.read_character_contracts.v1` | Contracts |
| `esi-mail.read_mail.v1` | Read mail |
| `esi-mail.send_mail.v1` | Send mail |
| `esi-calendar.read_calendar_events.v1` | Calendar |
| `esi-planets.manage_planets.v1` | Planetary Interaction |
| `esi-location.read_location.v1` | Location |
| `esi-location.read_online.v1` | Online status |
| `esi-killmails.read_killmails.v1` | Killmails |
| `esi-characters.read_standings.v1` | Standings |
| `esi-characters.read_notifications.v1` | Notifications |
| `esi-clones.read_clones.v1` | Clone info |
| `esi-clones.read_implants.v1` | Implants |
| `esi-characters.read_blueprints.v1` | Blueprints |
| `esi-fittings.read_fittings.v1` | Fittings |
| `esi-search.search_structures.v1` | Character search (mail recipients) |

## Project Structure

```
eve-dashboard/
├── config/                      # Django project settings
│   ├── settings/
│   │   ├── base.py              # Shared settings
│   │   ├── local.py             # Development (DEBUG, SQLite fallback)
│   │   └── production.py        # Production (SSL, HSTS, Gunicorn)
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
├── apps/
│   ├── core/                    # Dashboard, shared utilities
│   ├── characters/              # SSO auth, character models, ESI services
│   ├── universe/                # EVE reference data & item browser
│   ├── planner/                 # Skill plan builder
│   ├── mail/                    # In-game mail (read, compose, delete)
│   ├── planetary/               # PI colony tracking
│   └── notifications/           # Event alerts (ntfy.sh)
├── templates/                   # Base templates, nav partials
├── static/
│   ├── css/
│   │   ├── eve-theme.css        # Theme variables (5 factions)
│   │   ├── tailwind.input.css   # Tailwind directives
│   │   └── tailwind.out.css     # Compiled Tailwind output
│   └── vendor/
│       ├── js/                  # htmx.min.js, sortable.min.js
│       └── fonts/               # Roboto, Roboto Mono, Material Icons
├── requirements/
│   ├── base.txt                 # Shared dependencies
│   ├── local.txt                # Dev dependencies (+ tqdm)
│   └── production.txt           # Production (+ gunicorn)
├── docker-compose.yml           # Development compose
├── docker-compose.production.yml
├── Dockerfile
├── Makefile                     # CSS build commands
├── tailwind.config.js
├── first_run.sh                 # Interactive setup script
└── .env.example
```

## Tech Stack

- **Backend**: Python 3.12, Django 5.1, DRF, Celery, Redis, PostgreSQL 16
- **Frontend**: HTMX 2.0, Tailwind CSS 3.4, SortableJS 1.15, Material Icons
- **Fonts**: Roboto, Roboto Mono (self-hosted, no CDN)
- **Deployment**: Docker, Docker Compose, Gunicorn, WhiteNoise

All frontend assets are self-hosted - the application runs fully offline with no external CDN dependencies.

## License

Released under the [MIT License](LICENSE).

### Trademark notice

This project is an unofficial third-party tool. It is not affiliated with,
endorsed by, or sponsored by CCP Games. EVE Online and all related logos and
trademarks are the property of CCP hf.
