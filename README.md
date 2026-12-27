# Market App

A multi-tenant e-commerce backend. Each client (tenant) gets its own store with products, plus an admin portal to manage that store.

Built with Django 5.2, Django REST Framework and PostgreSQL 17. Login is by email OTP only; there are no passwords.

**Status:** end-user and store-admin login, tenant middleware, both profile endpoints, the catalog tables, and the admin category, product and variant APIs, an admin portal (login, categories, products with variants and images) and a storefront (browse, search, cart, sign-in by email code, saved delivery addresses, checkout with cash on delivery, order history and cancelling, and order placed/cancelled emails). Admins manage orders under `/admin/orders`. Product images are uploaded through the admin APIs (files are stored in `backend/media/`). Online payments are not built yet.

## Prerequisites

- Docker and Docker Compose (recommended)
- Optional, to run tests or commands on the host: Python 3.10+ and a virtualenv with `backend/requirements.txt` installed

## Configuration

Create a `.env` file in the repo root (or in `backend/`). Variables already set in your shell take priority.

| Variable | Required | Notes |
|---|---|---|
| `SECRET_KEY` | yes | Django secret key |
| `JWT_SECRET_KEY` | yes | Signs access tokens |
| `DEBUG` | no | `true` or `false`; default `false` |
| `ALLOWED_HOSTS` | no | Comma separated; default `localhost,127.0.0.1` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | no | Default `marketdb`, `postgres`, `postgres` |
| `DB_HOST`, `DB_PORT` | no | Default `db`, `5432` (the Compose network) |
| `JWT_ACCESS_TOKEN_LIFETIME` | no | Minutes; default 15 |
| `JWT_REFRESH_TOKEN_LIFETIME` | no | Days; default 30 |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | no | Read by settings; no feature uses them yet |

Do not `source` the `.env` file: `SECRET_KEY` may contain shell metacharacters.

## Run with Docker

From the repo root:

```bash
docker compose up --build
```

This starts PostgreSQL (published on host port 5444), runs `migrate`, then serves the API at http://localhost:8787.

## First-time setup

A fresh database needs two rows before anything works.

**1. The tenant.** Each client is reached by its own domain (the `Host` header must match `Client.domain` of an `ACTIVE` client, otherwise 404 "Unknown tenant"). No migration creates one:

```bash
docker compose exec backend python manage.py shell -c "
from clients.models import Client
Client.objects.create(name='Demo Store', email='store@example.com', domain='demo.localhost', status='ACTIVE')
"
```

For development use domains ending in `.localhost` (for example `demo.localhost`): browsers send them to your own machine, so no `/etc/hosts` edit is needed. Open `http://demo.localhost:5173`. (curl needs `--resolve` or a `Host` header for these names.) The super user signs in on the domain of the platform client (`PLATFORM_CLIENT_ID`, default 1).

**2. Admins.** Admin login never creates accounts. Create the one super user (who adds clients and their admins in the portal under Clients), and, for a client made by hand, its one admin:

```bash
docker compose exec backend python manage.py create_super_user --email root@example.com --name "Root"
docker compose exec backend python manage.py create_store_admin --client 1 --email admin@example.com --name "Admin"
```

**3. Demo data (optional).** Fill a client's store with sample categories, products and pictures, banners, customers and orders. It only adds what is missing, so it is safe to run again (`--no-orders` skips the customers and orders). The orders also print their emails in the backend log.

```bash
docker compose exec backend python manage.py seed_demo_data --client 1
```

## Try the API

Emails use the console backend, so OTPs appear in the server log (`docker compose logs -f backend`).

Customer login (the account is created if it does not exist):

```bash
curl -X POST localhost:8787/api/auth/send-otp/ -H 'Content-Type: application/json' -d '{"email": "me@example.com"}'
curl -X POST localhost:8787/api/auth/verify-otp/ -H 'Content-Type: application/json' -d '{"email": "me@example.com", "otp": "123456"}'
curl localhost:8787/api/users/me/ -H 'Authorization: Bearer <access_token>'
```

Store admin login uses the same calls under `/api/admin/`:

```bash
curl -X POST localhost:8787/api/admin/auth/send-otp/ -H 'Content-Type: application/json' -d '{"email": "owner@example.com"}'
curl -X POST localhost:8787/api/admin/auth/verify-otp/ -H 'Content-Type: application/json' -d '{"email": "owner@example.com", "otp": "123456"}'
curl localhost:8787/api/admin/me/ -H 'Authorization: Bearer <access_token>'
curl localhost:8787/api/admin/categories/ -H 'Authorization: Bearer <access_token>'
```

Verify returns `access_token` and `refresh_token`. Use `auth/refresh/` (body `{"refresh_token": "..."}`) to get a new pair and `auth/logout/` to revoke a refresh token.

An OTP expires after 5 minutes, is single use and allows 5 attempts. `send-otp/` and `verify-otp/` are rate limited per IP.

## Frontend (storefront and admin portal)

React, Vite, TypeScript and Tailwind, in `frontend/`. It needs Node 20+ and the backend running on port 8787 with the first-time setup above done.

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run build    # type check and production build
```

The dev server proxies `/api` to `http://localhost:8787`, so the browser sees one origin and no CORS setup is needed. The storefront is at http://localhost:5173/ and the admin portal at http://localhost:5173/admin. Sign in at `/admin/login` with a store admin's email; the code appears in the backend log. Access and refresh tokens are kept in `localStorage`, so the portal should not render untrusted HTML.

## Tests

The tests create their own tenant row in the temporary test database, so no setup is needed.

```bash
docker compose exec backend python manage.py test
docker compose exec backend python manage.py test user_authentication.tests.SomeTestCase.test_name   # one test
```

On the host, with the repo's `venv/` and Compose running (Postgres is on port 5444):

```bash
cd backend
DB_HOST=localhost DB_PORT=5444 ../venv/bin/python manage.py test
```

## Project layout

All code is in `backend/`; the Django project is `marketapp/`.

- `clients`: the tenant model and `TenantMiddleware`
- `users`: end-user model and profile endpoint
- `user_authentication`: OTP login, JWT access tokens and refresh tokens
- `store_admins`: admin accounts (roles `SUPER_USER` and `ADMIN`), admin login, profile and the `create_super_user` and `create_store_admin` commands
- `catalog`: categories, products, variants and images (images are uploaded files stored in `backend/media/`; Django serves them at `/media/` only when `DEBUG=true`)
- `frontend/`: the storefront and the admin portal (see above)
