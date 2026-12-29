# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Multi-tenant e-commerce platform: each client (tenant) gets its own store where it lists products, plus an admin portal to manage that store. Built so far: end-user and store admin authentication, tenant middleware, both profile endpoints, the catalog tables, admin category, product and variant APIs, an admin portal and a browse-only storefront (API and frontend). Shoppers can sign in, fill a cart, check out (cash on delivery), see and cancel their orders; admins manage orders in the portal. Online payments do not exist.

Login is email OTP only. Do not add passwords.

Backend: Django 5.2 + DRF on PostgreSQL 17. Frontend (`frontend/`, admin portal only): React + Vite + TypeScript, Tailwind, React Router, TanStack Query, react-hook-form + zod. The Django project is `backend/marketapp/`. `readme.md` is empty.

## Commands

Docker Compose, from the repo root (the backend runs `migrate`, then `runserver` on port 8787):

```bash
docker compose up --build
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py test
docker compose exec backend python manage.py test user_authentication.tests.SomeTestCase.test_name   # single test
```

On the host, use the root `venv/` from `backend/`. Compose publishes Postgres on host port 5444:

```bash
DB_HOST=localhost DB_PORT=5444 ../venv/bin/python manage.py test
```

- `settings.py` loads `backend/.env` and then the root `.env`; variables already set in the shell win. Do not `source` the env file, as `SECRET_KEY` contains shell metacharacters.
- The host venv is Python 3.10 and its package versions can differ from `requirements.txt`; the Docker image is Python 3.13.
- No linter or formatter is configured. Tests live in `tests.py` in `users`, `user_authentication`, `store_admins` and `catalog`, plus `catalog/test_category_api.py`.

## Architecture

### Tenancy

`clients.middleware.TenantMiddleware` sets `request.client` from the request's `Host` header (port ignored, lower case) by matching `Client.domain`; an unknown or `INACTIVE` domain returns 404 "Unknown tenant", so deactivating a client takes its store and admin login offline. There is no fixture: a fresh database (including a test database) needs `Client` rows whose `domain` matches the host (tests use `testserver` for id=1). In dev use `*.localhost` domains (browsers resolve them to this machine without a hosts entry) and browse `http://<domain>:5173`.

Tenant data is isolated only by filtering on the client in each query. `User` is unique per client on email and on phone number, and needs at least one of the two.

### Two user domains

- End users: `users` + `user_authentication`, mounted at `/api/users/` and `/api/auth/` in `marketapp/urls.py`.
- Store admins (admin portal): `store_admins`, mounted at `/api/admin/`. Login, `GET me/` (either role), the store APIs below, and the clients API. There are exactly two roles: **`SUPER_USER`** (one in the whole system, a row on the platform client `PLATFORM_CLIENT_ID`, default 1, signing in on that client's domain) and **`ADMIN`** (exactly one per client). Both are enforced by DB constraints. `StoreAdminAPIView` (store data) allows only `ADMIN`; `SuperUserAPIView` allows only `SUPER_USER`, so neither role can reach the other's screens.
- Dashboard: `GET /api/admin/dashboard/` (either role, `store_admins/dashboard.py`) returns the numbers for the caller's role in about five plain queries: an `ADMIN` gets their store's sales (excluding cancelled), orders by status, active products, customers, low stock (5 or fewer) and the last 5 orders; the `SUPER_USER` gets client counts, platform-wide totals and the newest clients. Keep it to counts; no per-row scans. The page is `pages/Dashboard.tsx`, the first screen after sign in.
- Customers (admin, read-only): `/api/admin/customers/` (`q`, `status`, `limit`/`offset`; order count and spend per customer from one grouped query, cancelled orders excluded) and `<id>/` (details, saved addresses, last 10 orders), in `users/admin_*.py`. Customers can't be edited or deactivated from here.
- Clients API (super user only, `clients/`): `/api/admin/clients/` (GET with `q`, `status`; POST creates the client and its admin in one transaction), `<id>/` (GET, PATCH, DELETE = `INACTIVE`) `<id>/activate/` and `PATCH <id>/admin/` (rename the client's one admin, change their email, or switch them `INACTIVE`/`ACTIVE`; a new email or switching off revokes their refresh tokens and pending codes). It returns client records, the admin and counts (products, orders, customers) only, never a client's own rows. The platform client cannot be deactivated.

```bash
# Demo categories, products with pictures, banners, customers and orders for a client (safe to repeat)
docker compose exec backend python manage.py seed_demo_data --client 1
docker compose exec backend python manage.py create_super_user --email root@example.com --name "Root"
docker compose exec backend python manage.py create_store_admin --client 1 --email admin@example.com --name "Admin"
```

### Catalog

`catalog` has `Category` (with an optional picture, uploaded at `POST /api/admin/categories/<id>/image/` and cleared with `DELETE`; shown on the home page tile, and the file is kept when cleared), `Product`, `ProductVariant` and `ProductImage`. Admin APIs exist for categories (`/api/admin/categories/`, `<id>/`) and for products and variants (`/api/admin/products/`, `<id>/`, `<id>/variants/`, `<id>/variants/<id>/`), for the client's `ADMIN`. Images are managed under `/api/admin/products/<id>/images/` and `.../<image_id>/`. The public storefront API is under `/api/store/` (below).

- Views extend `StoreAdminAPIView`; writes go through `CategoryService`, `ProductService` or `VariantService` (`services.py`, `product_services.py`), which locks the store's row so concurrent requests cannot break the tree or duplicate a slug, then calls `full_clean()`. Input serializers check shape only.
- A slug is generated from the name when omitted (numbered if taken) and does not change on rename.
- Nothing is hard deleted through the API. `DELETE` on a category sets it and its subcategories to `INACTIVE` and keeps products attached; `DELETE` on a product sets `ARCHIVED`, and on a variant `INACTIVE`. Images follow the same rule (`INACTIVE`, row and file kept, hidden from the API).

- Each store manages its own categories, nested through `parent`, at most 3 levels (`MAX_CATEGORY_DEPTH`). A product has exactly one category.
- Price and whole-unit stock live on `ProductVariant`, whose `options` JSON holds choices such as size and color. Every product is created with at least one variant (`{}` if it has no options), and an `ACTIVE` product must keep at least one `ACTIVE` variant (enforced by `ProductService.require_sellable`). Option values are not normalised.
- Product images are uploaded as multipart files (JPEG, PNG or WebP by decoded format, at most 5 MB, at most 10 active per product) and stored under `MEDIA_ROOT` (`backend/media/`, git-ignored) with a random name. `ImageService` is in `product_image_services.py`. Django serves `/media/` only when `DEBUG` is on. An image may link to one variant of its own product.
- Same-store, depth and loop rules are in the models' `clean()`, which only `full_clean()` runs. Code that writes catalog rows must call it.

### Storefront

Public, read-only, no login: `/api/store/` (store name), `banners/` (the home page slides), `bestsellers/` (see below), `products/<slug>/reviews/` (see Reviews), `categories/`, `products/` (`category` slug, `q`, `ordering` = `newest|price_asc|price_desc|rating` (best rated first, unreviewed last), `min_price`/`max_price` against the product's starting price, `in_stock`, `limit`/`offset`) `products/<slug>/` and `products/<slug>/similar/` (up to 4 other visible products: the same category first, then the categories above it with their subcategories, in stock and best rated first). Public reads never write a row (`StorefrontService.settings` returns an unsaved defaults row when a store has none). The home page loads from one request, `GET /api/store/home/` (`banners`, `categories_section`, `latest`, `bestsellers`, `custom`, each the same as its own endpoint; both come from `storefront_payloads.py`); `useStoreHome` puts the parts in the query cache so the slider and rows ask for nothing more. Views extend `PublicAPIView`; `StorefrontService` (`storefront_services.py`) holds the visibility rules and serializers in `storefront_serializers.py` expose only public fields (no status or stock counts, only `in_stock` and a `low_stock` flag on a variant when 5 or fewer are left, never the number).

- A category is visible when it and all its ancestors are `ACTIVE`; a product is visible when it is `ACTIVE`, in a visible category and has at least one `ACTIVE` variant. Inactive variants and images are hidden. A category page includes its subcategories' products.
- All prices are Indian rupees by design: there is no currency field or setting, and the API returns plain decimal strings. The frontend formats them with `formatPrice` in `src/lib/money.ts` (₹, Indian digit grouping). Do not add per-store currencies unless asked.

- Policies: `catalog.StorePolicy` (kind `PRIVACY`, `REFUND`, `TERMS` or `SHIPPING`, plain text up to 50,000 characters, one per store), edited by the `ADMIN` at `GET /api/admin/policies/` and `PUT /api/admin/policies/<slug>/` (`privacy-policy`, `refund-policy`, `terms-of-service`, `shipping-policy`; empty text unpublishes), and read by shoppers at `GET /api/store/policies/<slug>/`. Shown as text with line breaks, never as HTML.
- Reviews: `catalog.ProductReview` (rating 1 to 5, optional comment up to 1000 characters, one per customer per product), through `ReviewService` (`review_services.py`). Only a signed-in customer with a non-cancelled order containing the product may write one (the form is simply not shown to anyone else, and reviews carry no "verified" label) (`PUT`/`GET`/`DELETE /api/store/products/<slug>/reviews/mine/`; `PUT` creates or edits, `DELETE` really removes it since it is the customer's own text). The public list is `GET .../reviews/` (newest first, first name only, with a summary of average, count and stars). Only `ACTIVE` reviews are public and counted; the admin hides or shows them at `/api/admin/reviews/` and `PATCH <id>/` (`INACTIVE`, never deleted), and editing does not unhide a hidden review. Product cards and the product page carry `rating_avg` and `rating_count` (subqueries in `StorefrontService.products`).
- Bestsellers: the admin chooses, at `GET`/`PUT /api/admin/bestsellers/` (`BestsellerService`), whether the section shows, where on the home page (`catalog.StorefrontSettings`: see Home rows) and up to 8 picked products in order (`Product.bestseller_position`; only `ACTIVE` products of the store). The storefront row (`StorefrontService.bestsellers`) shows visible picks first and, when fewer than 4 are picked, tops the row up to 4 with the products that sold the most units (cancelled orders excluded); 4 or more picks are all shown. It is empty, and hidden, when nothing is picked and nothing has sold.
- Home rows: Categories, Latest, Bestsellers and Custom each have a show/hide switch, a title (empty = the default "Categories", "Latest", "Bestsellers", "Featured"; the public APIs return the resolved title) and a place (`StorefrontSettings.Placement`: `TOP` after the slider or `BOTTOM`; rows in the same place show as Categories, Latest, Bestsellers, Custom). Categories (`GET`/`PUT /api/admin/categories-section/`, `CategoriesRowService`; public `GET /api/store/categories-section/`) is the category tiles: with no picks every visible top level category, otherwise the admin's picks (any active category, up to 12, in order; `Category.tile_position`; hidden picks are skipped; the public endpoint returns the resolved `categories`); its colour is `general.categories_color`. Latest (`GET`/`PUT /api/admin/latest/`, `LatestService`; public `GET /api/store/latest/`) is automatic: the newest visible products, 4, 8 or 12 of them. Custom (`GET`/`PUT /api/admin/custom-section/`, `CustomSectionService`; public `GET /api/store/custom/`) shows only the up to 8 products the admin picks (`Product.custom_position`), no auto-fill. All in `home_section_*.py`; Bestsellers keeps its own files and takes a `title` too. The admin menu groups them under one "Store design" parent (`AppShell`): Slider (banners, `/admin/slider`), Categories (the row, `/admin/category-tiles`), Best sellers (`/admin/best-sellers`), Latest (`/admin/latest`), Spotlight (Custom, `/admin/spotlight`) and Colours & logo (the theme, `/admin/colours-logo`); the old addresses redirect, and the pick list is the shared `components/ProductPicks.tsx`.
- Theme: the `ADMIN` sets four colours (`#rrggbb`, empty = built-in look; the button colour is `button_color`) on `catalog.StorefrontSettings` (storage: JSON columns `general` for the colours, `bestsellers`, `latest` and `custom` for each home row's enabled/placement/title/color(/count), and plain columns for logo, favicon, widths, switches and the gradient; `settings.latest_title` etc. are shortcuts, checked in `clean()`; the API is flat) at `GET`/`PUT /api/admin/theme/` (`ThemeService`, `theme_services.py`): page background, surface (header, footer, cards), text and accent (buttons, cart badge). The public `GET /api/store/` returns them as `data.theme`. `StoreShell` sets them as CSS variables and `data-*` flags on `.store-root`, and `index.css` re-colours the storefront's existing slate classes under those flags (blank = untouched); the button text colour is picked automatically. The gradient and the section colours each have an on/off switch (`gradient_bg_enabled`, `sections_bg_enabled`): the colours are kept while a switch is off, and the public `GET /api/store/` returns them blank (`ThemeService.current(public=True)`), while the admin `GET` returns everything. It also takes a gradient background (`gradient_bg_color` is the end colour, `gradient_bg_direction` is `DOWN`, `RIGHT` or `DIAGONAL`; it needs `background_color`, checked in `StorefrontSettings.clean()`; `lib/theme.ts` `backgroundStyle` builds the CSS) and optional colours for the home page Categories, Latest and Bestsellers sections (`categories_color`, `latest_color`, `bestsellers_color`, `custom_color`; a section with a colour gets a full-width band behind it that covers the whole row with no gap above or below: home rows sit directly against each other and carry their own vertical padding, see `HomeSection` in `components/store/Container.tsx`). `banner_width` (the slider) and `sections_width` (the rows) are `NARROW` (64rem), `STANDARD` (72rem), `WIDE` (96rem, default) or `FULL` (the whole screen; a full width banner has no side space or rounded corners): `StoreShell` leaves the home page (`/`) to lay itself out and centres every other page with `Container`. The same page takes a logo (replaces the name in the header) and a favicon (set on the browser tab, along with the page title), uploaded at `POST`/`DELETE /api/admin/theme/logo/` and `favicon/` (`ThemeImageService`, JPEG/PNG/WebP up to 5 MB, stored under `brand/<store id>/`, the file kept when removed); `data.theme.logo` and `.favicon` are URLs or null. The admin page is `pages/Theme.tsx` (live preview, contrast warning). Other storefront pages are at most `96rem` wide.
- Banners: `catalog.Banner` (picture, order, status and the optional title, subtitle, button label and link: only the picture is required; with a link but no button label the whole picture is the link) are the store's home page slides, managed by the `ADMIN` at `/api/admin/banners/` and `<id>/` (multipart for the picture, `BannerService`, at most 10 `ACTIVE`; `DELETE` only hides it, `PATCH status` shows it again). A link is a path starting with `/` or an `http(s)://` address. The home page shows `HeroSlider` (autoplay pauses on hover and focus, and is off with reduced motion), a Categories section (picture tiles for the top level categories that stretch to fill the row) and a Latest row (`LatestProducts`, the 4 newest), in the order the admin set. That is the whole home page: the full product list ("All products") is at `/products`, and also on category pages, searches and filtered views. There is no category sidebar: a category page shows a breadcrumb plus chips for its subcategories (siblings on a last-level category), a search page shows the top level chips, and the price and stock filters are a bar above the products (all in `pages/store/Catalog.tsx`).

### Orders

`orders` has `Order` and `OrderItem`. Customers pay cash on delivery only; there is no online payment, delivery fee or tax (`total` equals `subtotal`). Prices are rupees.

- Customer APIs (signed-in customers, under `/api/store/`): `orders/` (GET history, POST place), `orders/<number>/`, `orders/<number>/cancel/`, plus the public `cart/check/`. The cart lives in the browser; `cart/check/` refreshes its lines and nothing is reserved until an order is placed.
- Admin APIs: `/api/admin/orders/` (list with `status` and `q`), `<number>/`, `<number>/status/` (`CONFIRMED`, `SHIPPED`, `DELIVERED` one step at a time, or `CANCELLED`) and `<number>/mark-paid/`. Orders are never deleted.
- All writes go through `OrderService` (`services.py`). It locks the store row, then the variant rows in id order, so stock cannot be oversold and order numbers (1001, 1002, ... per store, shown as `ORD-1001`) are never reused. Placing an order reduces stock; cancelling returns it. Prices always come from the database, and The delivery address is one `Order.shipping_address` JSON column (keys `name`, `phone`, `line1`, `line2`, `city`, `state`, `pincode`, checked in `Order.clean()`); the API still takes and returns the flat `shipping_*` fields, and `order.shipping_city` etc. are read-only shortcuts. `OrderItem` snapshots the name, SKU, options, price and picture (the storage name of the variant's or product's image; images are only hidden, never deleted, so it stays valid).
- A variant is orderable under the same rules as storefront visibility (`StorefrontService.visible_category_ids`). Customers can cancel until the order ships; the store can cancel until it is delivered.

- Emails: `orders/emails.py` sends the customer a plain-text email when an order is placed and when it is cancelled (by them or the store), through the same Django mail setup as login codes (console backend for now, so they appear in the server log). They are sent with `transaction.on_commit`, so nothing goes out for a rolled-back order, and a mail failure is only logged: it never fails or undoes an order. Customers with no email address get none. Confirmed, shipped and delivered send nothing.
- Saved addresses: `users.Address` (up to 10 per customer, one default, enforced by a partial unique constraint) with `AddressService` in `users/address_services.py`, at `/api/users/addresses/` and `<id>/` for signed-in customers. Unlike catalog rows these are really deleted (they are personal data); orders keep their own copy of the address, so editing or removing a saved one never changes an order. Checkout lets the shopper pick a saved address or type a new one, and optionally save it.

### Frontend

`frontend/` holds the storefront at `/` (`/c/<slug>`, `/p/<slug>`, `/cart`, `/login`, `/checkout`, `/orders`, `/account/addresses`, in `pages/store/` and `components/store/`) and the admin portal under `/admin` (loaded lazily). The footer links to `/policies/<slug>` pages: Copyright is a fixed line, and privacy, refund, terms and shipping hold plain text the `ADMIN` writes under Policies. `npm run dev` serves it on 5173 and proxies `/api` to the backend on 8787 (no CORS). `npm run build` type checks, `npm run lint` runs oxlint.

- The admin portal and the storefront sign in separately: `lib/api.ts` keeps two sessions (`'admin'`, `'customer'`) with their own `localStorage` tokens and refresh, chosen per call with `session` (default admin). `lib/auth.tsx` and `lib/customerAuth.tsx` are their React contexts (the admin one wraps only the admin routes, via `AdminAuthLayout`, so the storefront never calls the admin API; the header's profile menu is `components/store/AccountMenu.tsx`, with Profile, Addresses, Orders and Log out); `components/OtpLoginForm.tsx` is the shared email-code form. The cart (`lib/cart.tsx`) is in `localStorage` as variant ids and quantities only; prices and stock always come from `/api/store/cart/check/`.
- `src/lib/api.ts` is the only place that calls `fetch`. It adds the Bearer token, refreshes once on a 401 (one refresh at a time, since a refresh token works once) and signs out if refresh fails. Tokens are in `localStorage`. Backend errors become `ApiError` with `fieldErrors` keyed by field path (`variants.1.sku`), which `lib/forms.ts` puts on the form fields.
- `src/api/` has typed calls and query hooks per resource; `src/pages/` has one file per screen; `src/components/ui/` holds hand-written shadcn-style primitives (the shadcn CLI could not reach its registry behind a TLS-intercepting proxy).
- Loading states use `components/ui/skeleton.tsx` (`Skeleton`, `LoadingRegion` with an `sr-only` "Loading…"), `ProductGridSkeleton` (storefront) and `components/PageSkeleton.tsx` (`TableSkeletonRows`, `PageSkeleton`, admin): no plain "Loading…" text. Both shells are responsive: the storefront header wraps the search onto its own row and folds the filter bar behind a button below `sm`; the admin sidebar becomes a slide-in menu below `md`, and long admin forms keep a sticky save bar.
- Every admin page uses the same root, `mx-auto w-full max-w-[100rem] space-y-5` (full width of the main area, no per-page narrow caps), and uses the room with columns rather than a narrow centred card: a list in two columns from `xl` (Reviews; the Slider stays a single stacked list), settings beside a list from `lg` (Best sellers, Spotlight, Latest, Policies tabs), the product images beside the product from `xl`. Keep new admin pages to the same root and put extra width to use the same way.
- Deleting in the UI means deactivating or archiving, matching the API. Product images are uploaded from the product edit page (`components/ProductImages.tsx`, multipart through `request`); `/media` is proxied like `/api`.

### Authentication

`users.User` is a plain passwordless model, not Django's auth user. `django.contrib.auth` and `contenttypes` are deliberately not installed (so no `auth_*` tables, and `request.user` is `None` when anonymous). Only `django.contrib.auth.hashers` is used, for OTP hashes.

- Flow: `send-otp/` (creates the user if missing) → `verify-otp/` → access + refresh tokens → `refresh/` (revokes the old refresh token and issues a new pair) → `logout/` (revokes the refresh token; access tokens stay valid until they expire).
- Layering: views validate with serializers and call `LoginOTPService` or `TokenService` (`services.py`). Services signal user errors with `AuthError` (views map it to 400) or DRF `AuthenticationFailed`. Public views extend `PublicAPIView`.
- Access tokens are HS256 JWTs (`tokens.py`). Refresh tokens are opaque random strings stored only as SHA-256 hashes. OTPs are stored hashed with Django's password hashers, expire after 5 minutes, are single use and allow 5 attempts. A new OTP cannot be requested while an unused one is unexpired, which also caps guessing.
- `LoginOTPService.verify` raises after its transaction block so that failed attempt counts are committed.
- Store admins share this flow and its tables. `StoreAdminLoginOTPService`, `StoreAdminTokenService` and `StoreAdminJWTAuthentication` subclass the customer classes and set which account they serve. `OtpVerification` and `RefreshToken` rows have exactly one of `user` or `store_admin`; every lookup must filter on the account so neither side can use the other's OTP or token. Access tokens carry `user_id` or `store_admin_id`.
- Admin login differs on purpose: it never creates accounts, and its responses never reveal whether an email is an admin's (no "already sent", delivery or attempt-limit errors).
- Admin endpoints extend `StoreAdminAPIView`, because the default authentication class only accepts customers.
- `authentication.JWTAuthentication` is the DRF default and scopes the user lookup to active users of `request.client`. Protected views need `IsAuthenticated` (there is no project-wide default permission). 
- `send-otp/` and `verify-otp/` are rate limited per IP (`DEFAULT_THROTTLE_RATES`, in-process cache). Tests clear the cache in `setUp`.
- `DEBUG` and `ALLOWED_HOSTS` come from the environment and default to off and localhost.
- Email uses the console backend, so OTPs appear in the server log.

### Model conventions

Models set an explicit `db_table` and `db_column`. The tenant foreign key is always named `client` (column `client_id`). Status and purpose values are `TextChoices` on their model. Status values are uppercase (`ACTIVE`, `INACTIVE`).

Imports are relative inside an app and absolute across apps.
