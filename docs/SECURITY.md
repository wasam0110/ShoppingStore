# Security

## Authentication

- All auth handled by **Supabase Auth** — no custom password storage
- JWTs verified server-side via Supabase `/auth/v1/user` endpoint
- Application profiles auto-created on first authenticated request
- Sessions auto-refreshed by Supabase client library
- `SUPABASE_SERVICE_ROLE_KEY` is backend-only — never sent to browser

## Authorization

All authorization decisions happen **server-side**. The frontend never dictates permissions.

```python
# Correct — server decides
@router.delete("/admin/products/{id}")
async def delete_product(
    product_id: str,
    user = Depends(require_permission("products.delete")),  # server checks this
    db: Session = Depends(get_db),
):
    ...
```

Never trust:
- `role=admin` in query parameters
- `is_admin=true` in request body
- User-supplied `user_id` values

## IDOR Protection

All customer-owned resources enforce `profile_id` match:

```python
# Orders — customer can only see their own
order = db.query(Order).filter(Order.id == order_id).first()
if order.profile_id != current_user.id:
    raise PermissionDeniedError()

# Addresses
address = db.query(Address).filter(Address.id == address_id).first()
if address.profile_id != current_user.id:
    raise PermissionDeniedError()
```

## Payment Security

Payment state flows **exclusively from Stripe webhooks**:

1. Webhook signature verified with `STRIPE_WEBHOOK_SECRET`
2. Webhook event ID checked for idempotency
3. Order status updated only after signature passes
4. Frontend never sets payment status

**Never stored:** card numbers, CVV, payment credentials.

## Inventory Security

The checkout service re-validates everything server-side:

```python
# prices are fetched from DB — never from request body
unit_price = variant.price  # from database

# stock checked with row-level locking
SELECT ... FROM product_variants WHERE id = ? FOR UPDATE
```

## HTTP Security Headers

Applied to all responses via `SecurityHeadersMiddleware`:

- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `X-XSS-Protection: 1; mode=block`

## CORS

`CORS_ORIGINS` is set to the exact frontend URL — not `*`.

## Rate Limiting

Enabled via Redis middleware (when `REDIS_URL` is configured):
- General endpoints: 100 requests/minute per IP
- Auth endpoints: 10 requests/minute per IP

## Input Validation

All request bodies validated with Pydantic v2:
- Type coercion
- Length limits
- Pattern constraints
- Enum validation
- Custom validators (e.g., password strength, slug format)

## File Upload Validation

Supabase Storage uploads validated for:
- MIME type (not just file extension)
- File size limit (configured via `STORAGE_MAX_FILE_SIZE_MB`)
- File signature (magic bytes)

## Audit Logging

All admin mutations recorded in `audit_logs`:
- Actor (profile_id + email)
- Action type
- Resource + resource ID
- Before/after data
- IP address + user agent
- Request ID

Audit logs are append-only — never modified.

## Error Handling

Production errors return safe messages:

```json
{
  "success": false,
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "message": "An unexpected error occurred. Please try again later."
  }
}
```

Never exposed: stack traces, SQL queries, internal paths, secrets.

## Security Test Coverage

The test suite explicitly tests:
- Unauthenticated access returns 401
- Customer accessing another customer's order returns 403/404
- Customer accessing admin endpoints returns 401/403
- Cannot add more stock than available → 409
- Cannot add draft products to cart → 404
- Cannot cancel a delivered order → 400
- Duplicate reviews rejected → 409
- Unapproved reviews not visible publicly
- Admin moderation requires `products.update` permission

## Secrets Management

- **Never commit** `.env`, `.env.local`, `*.env` files
- `.gitignore` covers all environment files
- Use Railway/Vercel environment variables for production secrets
- `SECRET_KEY` must be at least 32 characters, cryptographically random
- Rotate `STRIPE_WEBHOOK_SECRET` if ever compromised
- Rotate `SUPABASE_SERVICE_ROLE_KEY` if ever exposed
