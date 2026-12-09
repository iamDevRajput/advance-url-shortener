<p align="center">
  <a href="https://advance-url-shortener.onrender.com">
    <img src="app/static/images/snaplink-logo.svg" alt="SnapLink" width="260">
  </a>
</p>

<p align="center">
  Modern, self-hostable URL shortener built with FastAPI, MongoDB, and real-time analytics.
</p>

<p align="center">
  <a href="https://advance-url-shortener.onrender.com"><kbd>Live Demo</kbd></a>
  <a href="https://advance-url-shortener.onrender.com/docs"><kbd>API Docs</kbd></a>
  <a href="https://github.com/iamDevRajput/advance-url-shortener"><kbd>Repository</kbd></a>
</p>

<p align="center">
  <a href="https://advance-url-shortener.onrender.com"><img src="app/static/previews/main.png" alt="SnapLink URL Shortener" width="100%"></a>
</p>

## About SnapLink

**SnapLink** is a full-featured URL shortener and link management platform powered by **FastAPI** and **MongoDB** (with optional Redis caching, Cloudflare Workers edge caching, OAuth 2.0, webhooks, and custom domains).

## Features

### Links & Management
- **Custom & Emoji Aliases** (`/<alias>`, including emoji codes)
- **Password Protection, Max Clicks & Expiry Dates**
- **Bot Blocking** per link
- **Tags & Bulk Operations** (bulk create, status toggle, expiry, tags, delete)
- **Claim Links** (shorten anonymously, then claim into an account)
- **Built-in QR Codes** (`/qr/image` PNG generation with zero external dependencies)
- **Custom Domains, Geo Targeting, A/B Splits, Link Scheduling & Custom Meta Tags** (feature-flag gated)

### Analytics & Developer API
- **Click Analytics** by time, country, city, browser, OS, device, and referrer
- **Public & Private Stats** (`/stats/<alias>` and dashboard analytics)
- **Exports** in CSV, XLSX, JSON, and XML
- **Versioned REST API (`/api/v1`)** with interactive Scalar docs at `/docs` and [OpenAPI spec](openapi.json)
- **Scoped API Keys** and **OAuth 2.0 Device Flow (PKCE)**

## Architecture

<p align="center">
  <a href=".github/assets/architecture.svg"><img src=".github/assets/architecture.svg" alt="SnapLink architecture" width="100%"></a>
</p>

- **Redirects & Caching:** Resolves aliases through optional Redis / edge caching with clean fallback to MongoDB.
- **Graceful Degradation:** Runs cleanly with **MongoDB alone** — Redis, OAuth providers, email (ZeptoMail), Sentry, hCaptcha, and Cloudflare are all optional.

## Deploying on Render

The repository includes a ready-to-use [`render.yaml`](render.yaml) Blueprint:

1. Create a free MongoDB Atlas cluster and allow `0.0.0.0/0` in Network Access.
2. Deploy [`iamDevRajput/advance-url-shortener`](https://github.com/iamDevRajput/advance-url-shortener) on Render and set `MONGODB_URI`.
3. `BILLING_PROVIDER=none`, `SECRET_KEY`, `JWT_SECRET`, and `APP_URL` (via `RENDER_EXTERNAL_URL`) are configured automatically.

## Local Development

```bash
git clone https://github.com/iamDevRajput/advance-url-shortener.git
cd advance-url-shortener
cp .env.example .env    # set MONGODB_URI, SECRET_KEY, and JWT_SECRET
uv sync
make dev
```

Or with Docker Compose:

```bash
cp .env.example .env
make docker-up
```

### Useful Commands

```bash
make dev             # run the app with reload
make test            # full test suite with coverage
make test-unit       # unit tests only
make lint            # ruff check
make format-check    # ruff format --check
make openapi         # regenerate openapi.json after changing routes or schemas
```
