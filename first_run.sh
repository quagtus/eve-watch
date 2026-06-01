#!/usr/bin/env bash
set -e

# ── Colors ────────────────────────────────────────────────────────────
BOLD='\033[1m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

header()  { echo -e "\n${BOLD}${CYAN}$1${NC}"; }
success() { echo -e "${GREEN}✓ $1${NC}"; }
warn()    { echo -e "${YELLOW}! $1${NC}"; }
error()   { echo -e "${RED}✗ $1${NC}"; }
ask()     { echo -en "${BOLD}$1${NC}"; }

# ── Mode selection ────────────────────────────────────────────────────
MODE="dev"
case "${1:-}" in
    -p|--production)
        MODE="prod"
        ;;
    -h|--help)
        cat <<EOF
Usage: $0 [--production]

  (no flag)         Local development setup (docker-compose.yml, LOCAL_MODE=True).
  --production, -p  Production setup (docker-compose.production.yml + Caddy + TLS).

Production prerequisites:
  • DNS A/AAAA record for your domain pointing at this host
  • Ports 80 and 443 open to the public internet
  • An ESI application registered at https://developers.eveonline.com/ with
    callback URL https://YOUR_DOMAIN/sso/callback/
EOF
        exit 0
        ;;
esac

if [ "$MODE" = "prod" ]; then
    COMPOSE_FILE="docker-compose.production.yml"
    COMPOSE="docker compose -f $COMPOSE_FILE"
else
    COMPOSE_FILE="docker-compose.yml"
    COMPOSE="docker compose"
fi

# ── Preflight checks ─────────────────────────────────────────────────
if [ "$MODE" = "prod" ]; then
    header "EVE WATCH - Production Setup"
    echo "This script will configure .env for a public deployment and start"
    echo "the stack behind Caddy with automatic Let's Encrypt TLS."
else
    header "EVE WATCH - First Run Setup (local dev)"
    echo "This script will configure your environment and start the application."
fi

if ! command -v docker &>/dev/null; then
    error "Docker is not installed. Please install Docker first."
    exit 1
fi

if ! docker compose version &>/dev/null; then
    error "'docker compose' is not available. Please install Docker Compose V2."
    exit 1
fi

if [ -f .env ]; then
    warn ".env file already exists."
    ask "Overwrite it? [y/N]: "
    read -r overwrite
    if [[ ! "$overwrite" =~ ^[Yy]$ ]]; then
        echo "Keeping existing .env file."
        SKIP_ENV=true
    fi
fi

# ── Configuration prompts ─────────────────────────────────────────────
if [ "$SKIP_ENV" != "true" ]; then
    header "Configuration"
    echo "Press Enter to accept the default value shown in brackets."
    echo ""

    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))" 2>/dev/null || openssl rand -base64 50 | tr -d '\n/')

    if [ "$MODE" = "prod" ]; then
        # ── Production prompts ────────────────────────────────────────
        echo "Production prerequisites — please confirm before continuing:"
        echo "  • DNS already points at this host"
        echo "  • Ports 80 and 443 are open"
        echo "  • Your ESI application's callback URL will be https://YOUR_DOMAIN/sso/callback/"
        echo ""

        while [ -z "${DOMAIN:-}" ]; do
            ask "Public domain (e.g. eve.example.com): "
            read -r DOMAIN
        done

        while [ -z "${ACME_EMAIL:-}" ]; do
            ask "Email for Let's Encrypt expiry notices: "
            read -r ACME_EMAIL
        done

        while [ -z "${POSTGRES_PASSWORD:-}" ]; do
            ask "Postgres password (will be written to .env): "
            read -rs POSTGRES_PASSWORD
            echo ""
            if [ -z "$POSTGRES_PASSWORD" ]; then
                warn "Empty password not allowed."
            fi
        done

        header "ESI Configuration"
        echo "Register at https://developers.eveonline.com/ — set callback URL to:"
        echo -e "  ${CYAN}https://${DOMAIN}/sso/callback/${NC}"
        echo ""

        ask "ESI Client ID: "
        read -r ESI_CLIENT_ID
        ESI_CLIENT_ID=${ESI_CLIENT_ID:-}

        ask "ESI Secret Key: "
        read -r ESI_SECRET_KEY
        ESI_SECRET_KEY=${ESI_SECRET_KEY:-}

        ESI_CALLBACK_URL="https://${DOMAIN}/sso/callback/"

        header "Janice market pricing (optional)"
        echo "Request a key on their Discord. Leave blank to disable Janice pricing."
        ask "Janice API Key []: "
        read -r JANICE_API_KEY
        JANICE_API_KEY=${JANICE_API_KEY:-}

        # ── Write production .env ─────────────────────────────────────
        header "Writing .env file"
        cat > .env <<EOF
# Django
SECRET_KEY=${SECRET_KEY}
ALLOWED_HOSTS=${DOMAIN}
CSRF_TRUSTED_ORIGINS=https://${DOMAIN}
LOCAL_MODE=False

# Database
POSTGRES_DB=eve_dashboard
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
DATABASE_URL=postgres://postgres:${POSTGRES_PASSWORD}@db:5432/eve_dashboard

# Redis
REDIS_URL=redis://redis:6379/0

# Celery
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

# ESI
ESI_CLIENT_ID=${ESI_CLIENT_ID}
ESI_SECRET_KEY=${ESI_SECRET_KEY}
ESI_CALLBACK_URL=${ESI_CALLBACK_URL}

# EVE Ref
EVE_REF_BASE_URL=https://ref-data.everef.net
EVE_REF_IMPORT_WORKERS=20

# Janice market pricing
JANICE_API_KEY=${JANICE_API_KEY}
JANICE_API_BASE_URL=https://janice.e-351.com/api/rest/v2
JANICE_MARKET_ID=2
JANICE_CACHE_TTL=3600
JANICE_BATCH_SIZE=200

# Production deploy
DOMAIN=${DOMAIN}
ACME_EMAIL=${ACME_EMAIL}
CONN_MAX_AGE=60
SECURE_SSL_REDIRECT=True

# HSTS — start short. Raise to 31536000 once HTTPS is verified.
SECURE_HSTS_SECONDS=300
SECURE_HSTS_INCLUDE_SUBDOMAINS=False
SECURE_HSTS_PRELOAD=False
EOF

        success ".env file created"
    else
        # ── Local dev prompts (legacy behaviour, with Janice added) ───
        ask "Web server port [8000]: "
        read -r WEB_PORT
        WEB_PORT=${WEB_PORT:-8000}

        ask "Enable local mode (skip authentication)? [Y/n]: "
        read -r LOCAL_INPUT
        if [[ "$LOCAL_INPUT" =~ ^[Nn]$ ]]; then
            LOCAL_MODE=False
        else
            LOCAL_MODE=True
        fi

        header "ESI Configuration (optional - needed for character features)"
        echo "Register at https://developers.eveonline.com/ to get these."
        echo "You can leave these blank and configure them later in .env"
        echo ""

        ask "ESI Client ID []: "
        read -r ESI_CLIENT_ID
        ESI_CLIENT_ID=${ESI_CLIENT_ID:-}

        ask "ESI Secret Key []: "
        read -r ESI_SECRET_KEY
        ESI_SECRET_KEY=${ESI_SECRET_KEY:-}

        ESI_CALLBACK_URL="http://localhost:${WEB_PORT}/sso/callback/"

        ask "Number of parallel import threads [20]: "
        read -r IMPORT_WORKERS
        IMPORT_WORKERS=${IMPORT_WORKERS:-20}

        header "Janice market pricing (optional)"
        echo "Request a key on their Discord. Leave blank to disable Janice pricing."
        ask "Janice API Key []: "
        read -r JANICE_API_KEY
        JANICE_API_KEY=${JANICE_API_KEY:-}

        header "Writing .env file"
        cat > .env <<EOF
# Django
SECRET_KEY=${SECRET_KEY}
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:${WEB_PORT}
LOCAL_MODE=${LOCAL_MODE}
WEB_PORT=${WEB_PORT}

# Database
DATABASE_URL=postgres://postgres:postgres@db:5432/eve_dashboard

# Redis
REDIS_URL=redis://redis:6379/0

# Celery
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

# ESI (register at https://developers.eveonline.com)
ESI_CLIENT_ID=${ESI_CLIENT_ID}
ESI_SECRET_KEY=${ESI_SECRET_KEY}
ESI_CALLBACK_URL=${ESI_CALLBACK_URL}

# EVE Ref
EVE_REF_BASE_URL=https://ref-data.everef.net
EVE_REF_IMPORT_WORKERS=${IMPORT_WORKERS}

# Janice market pricing
JANICE_API_KEY=${JANICE_API_KEY}
JANICE_API_BASE_URL=https://janice.e-351.com/api/rest/v2
JANICE_MARKET_ID=2
JANICE_CACHE_TTL=3600
JANICE_BATCH_SIZE=200
EOF

        success ".env file created"
    fi
fi

# ── Source .env ───────────────────────────────────────────────────────
source .env 2>/dev/null || true
WEB_PORT=${WEB_PORT:-8000}

# ── Build containers ──────────────────────────────────────────────────
header "Building Docker containers"
$COMPOSE build
success "Containers built"

# ── Start dependencies ────────────────────────────────────────────────
header "Starting database & redis"
$COMPOSE up -d db redis
echo "Waiting for database to be ready..."

RETRIES=30
until $COMPOSE exec -T db pg_isready -U "${POSTGRES_USER:-postgres}" -q 2>/dev/null; do
    RETRIES=$((RETRIES - 1))
    if [ $RETRIES -le 0 ]; then
        error "Database failed to start within timeout."
        exit 1
    fi
    sleep 1
done
success "Database is ready"

# ── Migrations ────────────────────────────────────────────────────────
header "Running database migrations"
if [ "$MODE" = "prod" ]; then
    # The 'migrate' one-shot service is wired into docker-compose.production.yml.
    $COMPOSE run --rm migrate
else
    $COMPOSE run --rm web python manage.py migrate
fi
success "Migrations applied"

# ── Reference data import ────────────────────────────────────────────
header "EVE Reference Data Import"
echo "The item/skill browser needs reference data from the EVE Ref API."
echo "This downloads ~51,000 item types, skills, dogma attributes, etc."
echo "It takes approximately 10-20 minutes depending on your connection."
echo ""

if [ "$MODE" = "prod" ]; then
    warn "In production this is a heavy first-time import; you can also do it later."
fi

ask "Import EVE reference data now? [Y/n]: "
read -r IMPORT_DATA

if [[ ! "$IMPORT_DATA" =~ ^[Nn]$ ]]; then
    echo ""
    $COMPOSE run --rm web python manage.py import_eve_ref
    success "Reference data imported successfully!"
else
    echo ""
    warn "Skipping data import."
    echo ""
    echo "To import reference data later, run:"
    echo ""
    echo -e "  ${CYAN}${COMPOSE} run --rm web python manage.py import_eve_ref${NC}"
    echo ""
fi

# ── Start all services ────────────────────────────────────────────────
header "Starting EVE WATCH"
$COMPOSE up -d
success "All services started!"

echo ""
echo -e "${BOLD}${GREEN}Setup complete!${NC}"
echo ""
if [ "$MODE" = "prod" ]; then
    echo -e "  Dashboard:  ${CYAN}https://${DOMAIN}/${NC}"
    echo -e "  Admin:      ${CYAN}https://${DOMAIN}/admin/${NC}"
    echo ""
    echo "First-boot notes:"
    echo "  • Caddy may take a minute to obtain the Let's Encrypt certificate."
    echo "  • Watch the cert dance with: docker compose -f $COMPOSE_FILE logs -f caddy"
    echo "  • Once HTTPS is verified, raise SECURE_HSTS_SECONDS in .env to 31536000."
else
    echo -e "  Dashboard:  ${CYAN}http://localhost:${WEB_PORT}/${NC}"
    echo -e "  Admin:      ${CYAN}http://localhost:${WEB_PORT}/admin/${NC}"
fi
echo ""
echo "Useful commands:"
echo -e "  ${CYAN}${COMPOSE} logs -f web${NC}       - View web server logs"
echo -e "  ${CYAN}${COMPOSE} stop${NC}              - Stop all services"
echo -e "  ${CYAN}${COMPOSE} up -d${NC}             - Start all services"
echo -e "  ${CYAN}${COMPOSE} down${NC}              - Stop and remove containers"
echo ""
