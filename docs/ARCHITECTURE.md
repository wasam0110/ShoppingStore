# Architecture

## Overview

Fashion Store is a single-brand clothing e-commerce platform. One brand, one store, no marketplace concepts.

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS |
| State (server) | TanStack Query |
| State (client) | React context |
| Forms | React Hook Form + Zod |
| Animation | Framer Motion |
| Backend | Python 3.11 + FastAPI |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Database | PostgreSQL (Supabase) |
| Auth | Supabase Auth |
| Storage | Supabase Storage |
| Cache | Redis |
| Payments | Stripe |
| Frontend host | Vercel |
| Backend host | Railway |

## Repository Structure

```
fashion-store/
├── frontend/          # React SPA
│   ├── src/
│   │   ├── api/       # Axios client
│   │   ├── context/   # Auth, Cart contexts
│   │   ├── hooks/     # Custom hooks
│   │   ├── layouts/   # Storefront, Account, Admin layouts
│   │   ├── lib/       # Supabase client
│   │   ├── pages/     # All route pages
│   │   ├── routes/    # Route definitions
│   │   ├── schemas/   # Zod validation schemas
│   │   ├── services/  # TanStack Query API hooks
│   │   ├── types/     # Shared TypeScript types
│   │   └── utils/     # Utilities
│   └── public/
│
├── backend/           # FastAPI application
│   ├── app/
│   │   ├── core/      # Config, DB, exceptions, logging
│   │   ├── dependencies/  # FastAPI auth dependencies
│   │   ├── middleware/    # Request ID, security headers
│   │   ├── models/    # SQLAlchemy models (41 tables)
│   │   ├── repositories/  # Database access layer
│   │   ├── routers/   # HTTP endpoint handlers
│   │   ├── schemas/   # Pydantic request/response schemas
│   │   ├── services/  # Business logic layer
│   │   └── utils/     # Helpers
│   ├── migrations/    # Alembic migrations
│   └── tests/         # Pytest test suite
│
├── docs/              # Documentation
├── .github/workflows/ # GitHub Actions CI
└── docker-compose.yml
```

## Request Flow

```
Browser
  │
  │ HTTPS
  ▼
Vercel (React SPA)
  │
  │ REST API calls with Supabase JWT
  ▼
Railway (FastAPI)
  │
  ├─► JWT verification (Supabase /auth/v1/user)
  ├─► Authorization check (DB role lookup)
  ├─► Service layer (business logic)
  ├─► Repository layer (DB queries)
  │
  ▼
Supabase PostgreSQL
```

## Authentication Flow

1. User signs in via Supabase Auth (email/password or Google OAuth)
2. Supabase issues a JWT access token
3. Frontend includes `Authorization: Bearer <token>` on every API call
4. FastAPI verifies the token against Supabase's `/auth/v1/user` endpoint
5. On success, FastAPI looks up the application profile by `supabase_user_id`
6. If no profile exists, one is auto-created and assigned the `customer` role
7. All subsequent authorization decisions use DB-stored roles/permissions

**The service role key never leaves the backend.**

## Authorization Model

Roles: `customer`, `admin`, `super_admin`

Permission strings follow `resource.action` format:
- `products.read / create / update / delete`
- `orders.read / update / refund`
- `inventory.read / update`
- `customers.read / update`
- `content.read / write`
- `analytics.read`

FastAPI dependency factories:
- `require_authenticated_user()` — 401 if not logged in
- `require_admin()` — 403 if not admin/super_admin
- `require_permission("perm.name")` — 403 if missing permission

## Database Design Principles

- UUID primary keys on all tables
- `Numeric(10, 2)` for all monetary values — never float
- Order items store **snapshots** of product data at purchase time
- Order addresses are **denormalized** (copied into order columns)
- Inventory is tracked at the variant level
- `reserved_quantity` prevents overselling during checkout
- All status values are enforced via `CHECK` constraints
- Audit log is append-only — never modified

## Inventory Safety

```
stock_quantity    = total physical stock
reserved_quantity = held by pending checkouts
available         = stock_quantity - reserved_quantity
```

Checkout uses `SELECT FOR UPDATE` (PostgreSQL row locking) to prevent
two users from buying the last item simultaneously.

## Payment Flow

```
Frontend checkout → POST /api/v1/checkout
                  → Validate cart (server-side)
                  → Reserve inventory
                  → Create Order (status=pending)
                  → Create Stripe PaymentIntent
                  → Return client_secret

Frontend → Stripe.confirmPayment(client_secret)
         → Stripe processes payment
         → Stripe sends webhook to POST /api/v1/webhooks/payment

Webhook → Verify Stripe signature
        → Check idempotency
        → Update Payment (status=succeeded)
        → Update Order (status=confirmed)
        → Finalize inventory (reserved→sold)
        → Trigger notifications
```

Payment state is **only** updated from verified Stripe webhooks.
The frontend never dictates payment success.
