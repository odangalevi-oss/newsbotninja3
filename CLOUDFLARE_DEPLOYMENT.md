# NewsBot Ninja — Cloudflare Workers deployment

This branch is the Cloudflare migration candidate. It does not change the Render deployment.

## Current architecture

- Flask routes are hosted by a Python Worker (worker.py).
- User, comments, newsletter-subscription and click-tracking data remain in Turso.
- The Worker uses Turso's HTTPS Hrana v2 SQL endpoint through newsbotninja/cloudflare_turso.py.
- Static files are served from newsbotninja/static.
- The database schema is initialized on the first request after the required secrets are present.
- The Worker never falls back to a local SQLite file.

## Required Worker secrets

Add these under Worker > Settings > Variables and Secrets > Secrets:

- TURSO_DATABASE_URL — the database URL, normally beginning with libsql://
- TURSO_AUTH_TOKEN — the database auth token
- SESSION_SECRET — a new, randomly generated value at least 32 characters long
- NEWS_API_KEY — the NewsAPI key used by the app

Do not commit real values to GitHub or put them in wrangler.jsonc.

## Build/runtime

Cloudflare's Python Worker runtime uses Pyodide. Flask is served using Cloudflare's WSGI adapter. For local testing/deployment with the CLI, run:

    uv run pywrangler dev
    uv run pywrangler deploy

## Features not enabled in this first Worker pass

Cloudflare Workers do not support Python threading, and their in-memory filesystem is not persistent. This migration therefore disables background login digests, SMTP email sending, and push delivery until those features are moved to Worker-compatible HTTP/queue services and persistent VAPID secrets are configured. Registration, login, news browsing, article tracking, comments, newsletter sign-ups, and admin pages remain in the Flask app and use Turso.

The separate Telegram bot in newsbotninja/bot.py is not started by this Worker; it needs its own always-on runtime or a separate migration.

## Important

Do not point the Android wrapper at the Worker until its health endpoint, login/registration, comments and admin pages have passed a live test. Do not merge this branch into main until those checks pass.
