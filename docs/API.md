# API Reference

Base URL: `https://your-backend.railway.app/api/v1`

All responses follow the standard envelope:

**Success:**
```json
{ "success": true, "data": {}, "message": "..." }
```

**Error:**
```json
{ "success": false, "error": { "code": "ERROR_CODE", "message": "Human-readable message" } }
```

**Paginated:**
```json
{
  "success": true,
  "data": {
    "items": [],
    "pagination": { "page": 1, "limit": 24, "total": 100, "total_pages": 5 }
  }
}
```

---

## Authentication

All protected endpoints require:
```
Authorization: Bearer <supabase-access-token>
```

---

## Auth

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/auth/profile` | ✓ | Get current user profile + role + permissions |
| PATCH | `/auth/profile` | ✓ | Update name, phone, avatar |
| GET | `/auth/admin/customers` | admin | List all customers |
| GET | `/auth/admin/customers/{id}` | admin | Get customer profile |
| POST | `/auth/admin/customers/{id}/suspend` | admin | Suspend account |
| POST | `/auth/admin/customers/{id}/roles/{role}` | admin | Assign role |

---

## Products

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/products` | - | List published products (filters: q, category, collection, min_price, max_price, size, color, gender, availability, sort, page, limit) |
| GET | `/products/{id}` | - | Get product by ID |
| GET | `/products/slug/{slug}` | - | Get product by slug |
| GET | `/products/featured` | - | Featured products (limit) |
| GET | `/products/new-arrivals` | - | New arrivals (limit) |
| GET | `/products/sale` | - | Sale products |
| GET | `/search` | - | Search products (q required) |
| GET | `/admin/products` | admin | List all products (any status) |
| POST | `/admin/products` | admin | Create product |
| GET | `/admin/products/{id}` | admin | Get product (any status) |
| PATCH | `/admin/products/{id}` | admin | Update product |
| DELETE | `/admin/products/{id}` | admin | Delete (draft/archived only) |
| POST | `/admin/products/{id}/publish` | admin | Publish product |
| POST | `/admin/products/{id}/archive` | admin | Archive product |
| POST | `/admin/products/{id}/variants` | admin | Add variant |
| PATCH | `/admin/variants/{id}` | admin | Update variant |

---

## Categories

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/categories` | - | List active categories |
| GET | `/categories/{id}` | - | Get category |
| GET | `/categories/{id}/products` | - | Products in category |
| POST | `/admin/categories` | admin | Create category |
| PATCH | `/admin/categories/{id}` | admin | Update category |
| DELETE | `/admin/categories/{id}` | admin | Delete category |

---

## Collections

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/collections` | - | List active collections |
| GET | `/collections/{slug}` | - | Get collection |
| GET | `/collections/{slug}/products` | - | Products in collection |
| GET | `/admin/collections` | admin | List all collections |
| POST | `/admin/collections` | admin | Create collection |
| PATCH | `/admin/collections/{id}` | admin | Update collection |
| DELETE | `/admin/collections/{id}` | admin | Delete collection |
| POST | `/admin/collections/{id}/products` | admin | Add product to collection |
| DELETE | `/admin/collections/{id}/products/{pid}` | admin | Remove product |

---

## Inventory

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/admin/inventory/{variant_id}/adjust` | admin | Adjust stock (+ or -) |
| GET | `/admin/inventory/low-stock` | admin | Variants at low-stock threshold |

---

## Cart

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/cart` | ✓ | Get cart (creates if missing) |
| POST | `/cart/items` | ✓ | Add item (validates stock server-side) |
| PATCH | `/cart/items/{id}` | ✓ | Update quantity |
| DELETE | `/cart/items/{id}` | ✓ | Remove item |
| DELETE | `/cart` | ✓ | Clear cart |
| GET | `/cart/validate` | ✓ | Validate cart before checkout |

---

## Wishlist

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/wishlist` | ✓ | Get wishlist |
| POST | `/wishlist/items/{product_id}` | ✓ | Add product |
| DELETE | `/wishlist/items/{product_id}` | ✓ | Remove product |

---

## Checkout

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/checkout` | ✓ | Create order from cart (idempotency_key required) |
| POST | `/coupons/validate` | ✓ | Validate coupon code |

### Checkout Request Body
```json
{
  "shipping_address": {
    "full_name": "Jane Doe",
    "address_line_1": "123 Main St",
    "city": "New York",
    "postal_code": "10001",
    "country": "US"
  },
  "coupon_code": "WELCOME10",
  "idempotency_key": "unique-client-generated-key"
}
```

### Checkout Response
```json
{
  "order_id": "uuid",
  "order_number": "ORD-XXXXXXXX-XXXX",
  "payment_id": "uuid",
  "client_secret": "pi_xxx_secret_xxx",
  "total_amount": "89.99"
}
```

---

## Orders

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/orders` | ✓ | List my orders |
| GET | `/orders/{id}` | ✓ | Get order (own only) |
| POST | `/orders/{id}/cancel` | ✓ | Cancel order (pending/confirmed only) |
| POST | `/orders/{id}/return` | ✓ | Request return (delivered only) |
| GET | `/admin/orders` | admin | List all orders |
| GET | `/admin/orders/{id}` | admin | Get any order |
| PATCH | `/admin/orders/{id}/status` | admin | Update status |
| POST | `/admin/orders/{id}/refund` | admin | Process refund |
| POST | `/admin/orders/{id}/shipment` | admin | Create shipment |

---

## Addresses

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/addresses` | ✓ | List my addresses |
| POST | `/addresses` | ✓ | Create address |
| GET | `/addresses/{id}` | ✓ | Get address (own only) |
| PATCH | `/addresses/{id}` | ✓ | Update address |
| DELETE | `/addresses/{id}` | ✓ | Delete address |
| POST | `/addresses/{id}/default` | ✓ | Set as default |

---

## Reviews

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/products/{id}/reviews` | - | List approved reviews |
| POST | `/products/{id}/reviews` | ✓ | Submit review (auto verified-purchase check) |
| PATCH | `/reviews/{id}` | ✓ | Update own review |
| DELETE | `/reviews/{id}` | ✓ | Delete own review |
| GET | `/admin/reviews` | admin | List all reviews |
| PATCH | `/admin/reviews/{id}` | admin | Approve/reject review |

---

## Content (CMS)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/content/homepage` | - | Homepage sections + announcement bar |
| GET | `/content/pages/{slug}` | - | Published page by slug |
| GET | `/content/faqs` | - | FAQ list (category filter optional) |
| GET | `/content/size-guides/{slug}` | - | Size guide |
| GET | `/admin/content/pages` | admin | All pages |
| POST | `/admin/content/pages` | admin | Create page |
| PATCH | `/admin/content/pages/{id}` | admin | Update page |
| GET | `/admin/content/homepage` | admin | All homepage sections |
| PATCH | `/admin/content/homepage` | admin | Update a section |

---

## Notifications

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/notifications` | ✓ | My notifications |
| PATCH | `/notifications/{id}/read` | ✓ | Mark as read |
| POST | `/notifications/read-all` | ✓ | Mark all as read |

---

## Analytics

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/analytics/event` | - | Track storefront event |
| GET | `/admin/analytics/overview` | admin | Dashboard metrics |
| GET | `/admin/audit-logs` | admin | Admin action audit trail |

### Analytics Event Body
```json
{
  "event_type": "product_view",
  "page_url": "/products/classic-tee",
  "product_id": "uuid"
}
```

**Allowed event types:** `page_view`, `product_view`, `search`, `add_to_cart`,
`remove_from_cart`, `wishlist_add`, `checkout_started`, `payment_started`,
`purchase`, `review_submitted`, `newsletter_signup`

---

## Webhooks

| Method | Path | Description |
|--------|------|-------------|
| POST | `/webhooks/payment` | Stripe payment webhook (verified via signature) |

---

## Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Full status including dependencies |
| GET | `/health/live` | Liveness probe (always 200) |
| GET | `/health/ready` | Readiness probe (503 if DB unavailable) |
