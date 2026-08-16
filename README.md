# MAISON — Fashion Store

A production-ready, single-brand clothing e-commerce platform.

## Overview

Single brand. Single store. No marketplace. No third-party sellers.

**Stack:** React + TypeScript + FastAPI + PostgreSQL + Supabase + Stripe

## Quick Start

### Backend
```bash
cd backend
cp .env.example .env      # Fill in your credentials
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs (API docs, dev only)
```

### Frontend
```bash
cd frontend
cp .env.example .env.local  # Fill in Supabase + API URL
npm install
npm run dev
# → http://localhost:5173
```

### Docker (backend + Redis)
```bash
docker-compose up
```

## Documentation

| Doc | Description |
|-----|-------------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, request flow, auth |
| [API.md](docs/API.md) | All 73 API endpoints |
| [DATABASE.md](docs/DATABASE.md) | 41-table schema, constraints, indexes |
| [SECURITY.md](docs/SECURITY.md) | Auth, IDOR, payment, inventory security |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | Railway + Vercel deployment guide |

## Features

**Storefront**
- Product catalog with categories, collections, and variants (size/color)
- Full-text search with filters (price, size, color, gender, availability)
- Product pages with image gallery, variant selector, stock status
- Shopping cart (server-authoritative pricing)
- Wishlist
- Checkout with Stripe payment
- Order history and tracking

**Customer Account**
- Email/password + Google OAuth (Supabase Auth)
- Order management with cancellation and returns
- Saved addresses
- Wishlist
- Notifications
- Profile management

**Admin Dashboard**
- Product and variant management (create, publish, archive)
- Order management with status updates, refunds, shipments
- Inventory tracking with low-stock alerts
- Customer account management
- Review moderation
- CMS: homepage sections, pages, FAQs, size guides
- Analytics overview (revenue, orders, customers)
- Audit log

**Platform**
- 73 API endpoints across 8 routers
- 41 database tables with full constraint coverage
- RBAC with granular permissions
- Stripe webhook with signature verification
- Idempotent checkout (no duplicate orders)
- Row-level inventory locking prevents overselling
- Order data snapshots (historical orders never change)
- Comprehensive audit logging

## Tests

```bash
# Backend (73 tests)
cd backend && pytest tests/ -v

# Frontend build
cd frontend && npm run build
```

## Deployment

- **Backend:** Railway (Dockerfile included)
- **Frontend:** Vercel (vercel.json included)

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for the complete production checklist.
