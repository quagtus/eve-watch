FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN echo 'alias manage="python /app/manage.py"' >> /etc/bash.bashrc \
    && echo 'alias tailwind="tailwindcss -i /app/static/css/tailwind.input.css -o /app/static/css/tailwind.out.css --minify"' >> /etc/bash.bashrc \
    && echo 'alias collectstatic="SECRET_KEY=build-placeholder DJANGO_SETTINGS_MODULE=config.settings python /app/manage.py collectstatic --noinput"' >> /etc/bash.bashrc

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl && \
    rm -rf /var/lib/apt/lists/*

# Download Tailwind CSS standalone CLI for the target arch (BuildKit sets TARGETARCH automatically)
ARG TARGETARCH
RUN case "${TARGETARCH}" in \
        amd64)  TW_ARCH=x64 ;; \
        arm64)  TW_ARCH=arm64 ;; \
        arm)    TW_ARCH=armv7 ;; \
        *)      echo "Unsupported TARGETARCH: ${TARGETARCH}" >&2; exit 1 ;; \
    esac && \
    curl -sL "https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.17/tailwindcss-linux-${TW_ARCH}" \
        -o /usr/local/bin/tailwindcss && \
    chmod +x /usr/local/bin/tailwindcss

# Pick which requirements file to install (dev compose overrides to local.txt).
ARG REQUIREMENTS=production.txt
COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/${REQUIREMENTS}

COPY . .

# Build Tailwind CSS
RUN tailwindcss -i static/css/tailwind.input.css -o static/css/tailwind.out.css --minify

# collectstatic — fail the build if it errors so we never ship an image with broken assets.
# We deliberately use production settings here (local.py imports dev-only browser-reload)
# and feed it placeholder env vars; collectstatic doesn't actually contact the DB or network.
RUN SECRET_KEY=build-placeholder \
    ALLOWED_HOSTS=build-placeholder \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    python manage.py collectstatic --noinput

# Non-root runtime user (UID 1000 matches typical host user; dev compose overrides with user:root)
RUN groupadd --system --gid 1000 app && \
    useradd --system --uid 1000 --gid app --home /app --shell /bin/bash app && \
    chown -R app:app /app

USER app

EXPOSE 8000

# Default to production; override via docker-compose environment
ENV DJANGO_SETTINGS_MODULE=config.settings.production

CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
