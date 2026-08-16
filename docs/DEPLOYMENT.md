# Deployment Guide

## Prerequisites

- Supabase project configured
- Railway account
- Vercel account
- Stripe account (for payments)
- GitHub repository

---

## 1. Supabase Setup

### 1.1 Create Project
1. Create a new project at [supabase.com](https://supabase.com)
2. Note: `Project URL`, `anon key`, `service_role key`

### 1.2 Configure Auth
In Supabase Dashboard → Authentication → Providers:
- Enable **Email** (with email confirmation)
- Enable **Google** (add OAuth credentials from Google Cloud Console)

Set redirect URLs:
```
https://your-domain.com/auth/callback
https://your-domain.com
```

### 1.3 Run Database Migrations
From the backend directory with your `DATABASE_URL` configured:
```bash
alembic upgrade head
```

### 1.4 Storage Buckets
Create buckets in Supabase Storage:
- `product-images` (public)
- `avatars` (public)
- `banners` (public)

Set appropriate RLS policies for each bucket.

---

## 2. Railway (Backend)

### 2.1 Deploy
1. Connect your GitHub repository to Railway
2. Set root directory: `backend`
3. Railway auto-detects the `Dockerfile`

### 2.2 Environment Variables
Set these in Railway → Variables:

```env
ENVIRONMENT=production
DATABASE_URL=postgresql://...          # Supabase connection string
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...       # Keep secret!
FRONTEND_URL=https://your-domain.com
CORS_ORIGINS=https://your-domain.com
REDIS_URL=redis://...                  # Optional: add Redis plugin
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
SECRET_KEY=random-32-char-string
SENTRY_DSN=https://...@sentry.io/...   # Optional
```

### 2.3 Stripe Webhook
1. In Stripe Dashboard → Webhooks → Add endpoint
2. URL: `https://your-backend.railway.app/api/v1/webhooks/payment`
3. Events to listen for:
   - `payment_intent.succeeded`
   - `payment_intent.payment_failed`
4. Copy the webhook secret to `STRIPE_WEBHOOK_SECRET`

### 2.4 Run Migrations on Deploy
Add a `railway.json` or use the start command:
```
alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 2.5 Health Checks
Railway health check endpoint: `GET /health/ready`

---

## 3. Vercel (Frontend)

### 3.1 Deploy
1. Import your GitHub repository in Vercel
2. Set root directory: `frontend`
3. Framework preset: **Vite**

### 3.2 Environment Variables
```env
VITE_API_URL=https://your-backend.railway.app
VITE_SUPABASE_URL=https://xxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
```

**Never add** `SUPABASE_SERVICE_ROLE_KEY` to Vercel.

### 3.3 SPA Routing
Add `vercel.json` to ensure all routes return `index.html`:
```json
{
  "rewrites": [{ "source": "/(.*)", "destination": "/" }]
}
```

### 3.4 Custom Domain
Set your domain in Vercel → Domains.
Update Supabase redirect URLs to include your production domain.

---

## 4. Production Checklist

```
[ ] Supabase project created
[ ] Database migrations applied (alembic upgrade head)
[ ] Supabase Auth providers configured (Email + Google)
[ ] Supabase Auth redirect URLs set
[ ] Storage buckets created with correct policies
[ ] Railway deployed with all env vars set
[ ] Stripe webhook configured and secret set
[ ] Vercel deployed with env vars set
[ ] Custom domain configured on Vercel
[ ] CORS_ORIGINS set to production frontend URL
[ ] HTTPS verified on both frontend and backend
[ ] Rate limiting working (test /api/v1/auth/profile repeatedly)
[ ] Admin account created and MFA enabled
[ ] Sentry error monitoring connected
[ ] E2E checkout flow tested with Stripe test cards
[ ] Mobile layout verified on real device
[ ] SEO meta tags verified
[ ] robots.txt and sitemap accessible
[ ] Legal pages published (privacy, terms, returns, shipping)
[ ] Backups enabled on Supabase
[ ] Restore procedure tested
```

---

## 5. Local Development

### Backend
```bash
cd backend
cp .env.example .env
# Fill in .env values

pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
cp .env.example .env.local
# Fill in .env.local values

npm install
npm run dev
```

### Full Stack with Docker Compose
```bash
cp backend/.env.example backend/.env
# Fill in backend/.env

docker-compose up
```

Backend: http://localhost:8000  
Frontend: http://localhost:5173 (run separately with `npm run dev`)  
API docs: http://localhost:8000/docs (development only)
