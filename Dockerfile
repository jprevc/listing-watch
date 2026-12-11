FROM python:3.12-slim

WORKDIR /app

COPY . .

VOLUME /app/data

# The web group includes the Notificators Plugin (Email, Pushover, ntfy) from plugins/notificators.
RUN pip install --no-cache-dir uv \
    && uv sync --frozen --no-dev --group web

ENV PATH="/app/.venv/bin:$PATH"

# The Core has no Spiders either, and so no browser. To crawl, build an image `FROM` this one that
# installs a Spider Plugin, plus whatever its Spiders need.

EXPOSE 8000

# Runs the web UI (Django + APScheduler).
ENTRYPOINT ["webui/docker-entrypoint.sh"]
