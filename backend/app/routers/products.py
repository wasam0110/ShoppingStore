"""
Product catalog router — /api/v1/products, /api/v1/categories, /api/v1/collections

Public endpoints:   no auth required
Admin endpoints:    require admin + specific permission
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.responses import paginated_response, success_response
from app.dependencies.auth import OptionalUser, require_permission
from app.models.auth import Profile
from app.models.product import Category, Collection, Product, ProductVariant
from app.schemas.product import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    CollectionCreate,
    CollectionResponse,
    CollectionUpdate,
    InventoryAdjustRequest,
    ProductCreate,
    ProductDetailResponse,
    ProductSummaryResponse,
    ProductUpdate,
    VariantCreate,
    VariantResponse,
    VariantUpdate,
)
from app.services.product import (
    CategoryService,
    CollectionService,
    ProductService,
    VariantService,
)

router = APIRouter(tags=["products"])


# ===========================
# Helpers
# ===========================

def _serialize_product_summary(product: Product, service: ProductService) -> dict:
    avg_rating, review_count = service.repo.get_average_rating(product.id)
    primary_image = next(
        (img.url for img in sorted(product.images, key=lambda i: i.position) if img.is_primary),
        next((img.url for img in product.images), None),
    )
    sizes = sorted({v.size for v in product.variants if v.is_active})
    colors = sorted({v.color for v in product.variants if v.is_active})
    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "short_description": product.short_description,
        "price": float(product.price),
        "compare_at_price": float(product.compare_at_price) if product.compare_at_price else None,
        "status": product.status,
        "is_featured": product.is_featured,
        "gender": product.gender,
        "average_rating": avg_rating,
        "review_count": review_count,
        "primary_image": primary_image,
        "available_sizes": sizes,
        "available_colors": colors,
    }


def _serialize_product_detail(product: Product, service: ProductService) -> dict:
    avg_rating, review_count = service.repo.get_average_rating(product.id)
    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "description": product.description,
        "short_description": product.short_description,
        "category_id": product.category_id,
        "category": {
            "id": product.category.id,
            "name": product.category.name,
            "slug": product.category.slug,
            "description": product.category.description,
            "image_url": product.category.image_url,
            "parent_id": product.category.parent_id,
            "position": product.category.position,
            "is_active": product.category.is_active,
            "seo_title": product.category.seo_title,
            "seo_description": product.category.seo_description,
        } if product.category else None,
        "gender": product.gender,
        "price": float(product.price),
        "compare_at_price": float(product.compare_at_price) if product.compare_at_price else None,
        "sku": product.sku,
        "material": product.material,
        "care_instructions": product.care_instructions,
        "status": product.status,
        "is_featured": product.is_featured,
        "seo_title": product.seo_title,
        "seo_description": product.seo_description,
        "images": [
            {"id": img.id, "url": img.url, "alt_text": img.alt_text,
             "position": img.position, "is_primary": img.is_primary}
            for img in sorted(product.images, key=lambda i: i.position)
        ],
        "variants": [
            {
                "id": v.id,
                "product_id": v.product_id,
                "sku": v.sku,
                "size": v.size,
                "color": v.color,
                "color_hex": v.color_hex,
                "price": float(v.price),
                "compare_at_price": float(v.compare_at_price) if v.compare_at_price else None,
                "stock_quantity": v.stock_quantity,
                "reserved_quantity": v.reserved_quantity,
                "available_quantity": v.available_quantity,
                "low_stock_threshold": v.low_stock_threshold,
                "weight": float(v.weight) if v.weight else None,
                "is_active": v.is_active,
            }
            for v in product.variants
        ],
        "average_rating": avg_rating,
        "review_count": review_count,
    }


def _serialize_category(cat: Category, product_count: int = 0) -> dict:
    return {
        "id": cat.id,
        "name": cat.name,
        "slug": cat.slug,
        "description": cat.description,
        "image_url": cat.image_url,
        "parent_id": cat.parent_id,
        "position": cat.position,
        "is_active": cat.is_active,
        "seo_title": cat.seo_title,
        "seo_description": cat.seo_description,
        "product_count": product_count,
    }


def _serialize_collection(col: Collection, product_count: int = 0) -> dict:
    return {
        "id": col.id,
        "name": col.name,
        "slug": col.slug,
        "description": col.description,
        "image_url": col.image_url,
        "is_active": col.is_active,
        "position": col.position,
        "seo_title": col.seo_title,
        "seo_description": col.seo_description,
        "product_count": product_count,
    }


# ===========================
# PUBLIC: Categories
# ===========================

@router.get("/categories")
async def list_categories(
    db: Session = Depends(get_db),
) -> dict:
    """Public: list all active categories."""
    service = CategoryService(db)
    cat_repo = service.repo
    categories = service.list_active()
    items = [_serialize_category(c, cat_repo.count_products(c.id)) for c in categories]
    return success_response(data=items, message="Categories retrieved")


@router.get("/categories/{category_id}")
async def get_category(
    category_id: str,
    db: Session = Depends(get_db),
) -> dict:
    service = CategoryService(db)
    cat = service.get_or_404(category_id)
    return success_response(
        data=_serialize_category(cat, service.repo.count_products(cat.id))
    )


@router.get("/categories/{category_id}/products")
async def list_category_products(
    category_id: str,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
) -> dict:
    service = CategoryService(db)
    service.get_or_404(category_id)  # validate exists

    prod_service = ProductService(db)
    products, total = prod_service.list_published(
        category_id=category_id, sort=sort, page=page, limit=limit
    )
    items = [_serialize_product_summary(p, prod_service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


# ===========================
# PUBLIC: Collections
# ===========================

@router.get("/collections")
async def list_collections(db: Session = Depends(get_db)) -> dict:
    """Public: list all active collections."""
    service = CollectionService(db)
    collections = service.list_active()
    items = [_serialize_collection(c, service.repo.count_products(c.id)) for c in collections]
    return success_response(data=items, message="Collections retrieved")


@router.get("/collections/{slug}")
async def get_collection(slug: str, db: Session = Depends(get_db)) -> dict:
    service = CollectionService(db)
    col = service.get_by_slug_or_404(slug)
    return success_response(
        data=_serialize_collection(col, service.repo.count_products(col.id))
    )


@router.get("/collections/{slug}/products")
async def list_collection_products(
    slug: str,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
) -> dict:
    col_service = CollectionService(db)
    col = col_service.get_by_slug_or_404(slug)

    prod_service = ProductService(db)
    products, total = prod_service.list_published(
        collection_id=col.id, sort=sort, page=page, limit=limit
    )
    items = [_serialize_product_summary(p, prod_service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


# ===========================
# PUBLIC: Products
# ===========================

@router.get("/products")
async def list_products(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    collection: str | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    size: list[str] | None = Query(default=None),
    color: list[str] | None = Query(default=None),
    gender: str | None = Query(default=None),
    availability: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    """Public: list published products with filters."""
    service = ProductService(db)

    # Resolve category slug → id
    category_id: str | None = None
    if category:
        cat_repo = CategoryService(db).repo
        cat = cat_repo.get_by_slug(category) or cat_repo.get_by_id(category)
        if cat:
            category_id = cat.id

    # Resolve collection slug → id
    collection_id: str | None = None
    if collection:
        col_repo = CollectionService(db).repo
        col = col_repo.get_by_slug(collection) or col_repo.get_by_id(collection)
        if col:
            collection_id = col.id

    products, total = service.list_published(
        category_id=category_id,
        collection_id=collection_id,
        gender=gender,
        min_price=min_price,
        max_price=max_price,
        sizes=size,
        colors=color,
        in_stock_only=(availability == "in_stock"),
        search=q,
        sort=sort,
        page=page,
        limit=limit,
    )
    items = [_serialize_product_summary(p, service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.get("/products/featured")
async def list_featured_products(
    limit: int = Query(default=8, ge=1, le=24),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    products = service.list_featured(limit=limit)
    items = [_serialize_product_summary(p, service) for p in products]
    return success_response(data=items)


@router.get("/products/new-arrivals")
async def list_new_arrivals(
    limit: int = Query(default=8, ge=1, le=24),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    products = service.list_new_arrivals(limit=limit)
    items = [_serialize_product_summary(p, service) for p in products]
    return success_response(data=items)


@router.get("/products/sale")
async def list_sale_products(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    products, total = service.list_sale(page=page, limit=limit)
    items = [_serialize_product_summary(p, service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.get("/products/slug/{slug}")
async def get_product_by_slug(slug: str, db: Session = Depends(get_db)) -> dict:
    service = ProductService(db)
    product = service.get_by_slug_or_404(slug)
    if product.status != "published":
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Product", slug)
    return success_response(data=_serialize_product_detail(product, service))


@router.get("/products/{product_id}")
async def get_product(product_id: str, db: Session = Depends(get_db)) -> dict:
    service = ProductService(db)
    product = service.get_published_or_404(product_id)
    return success_response(data=_serialize_product_detail(product, service))


@router.get("/search")
async def search_products(
    q: str = Query(min_length=1),
    category: str | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    size: list[str] | None = Query(default=None),
    color: list[str] | None = Query(default=None),
    gender: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    """Public: full-text product search."""
    service = ProductService(db)
    products, total = service.list_published(
        search=q,
        gender=gender,
        min_price=min_price,
        max_price=max_price,
        sizes=size,
        colors=color,
        sort=sort,
        page=page,
        limit=limit,
    )
    items = [_serialize_product_summary(p, service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


# ===========================
# ADMIN: Categories
# ===========================

@router.post("/admin/categories")
async def admin_create_category(
    body: CategoryCreate,
    current_user: Profile = Depends(require_permission("products.create")),
    db: Session = Depends(get_db),
) -> dict:
    service = CategoryService(db)
    cat = service.create(body, actor=current_user)
    return success_response(data=_serialize_category(cat), message="Category created")


@router.patch("/admin/categories/{category_id}")
async def admin_update_category(
    category_id: str,
    body: CategoryUpdate,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = CategoryService(db)
    cat = service.update(category_id, body, actor=current_user)
    return success_response(data=_serialize_category(cat), message="Category updated")


@router.delete("/admin/categories/{category_id}")
async def admin_delete_category(
    category_id: str,
    current_user: Profile = Depends(require_permission("products.delete")),
    db: Session = Depends(get_db),
) -> dict:
    service = CategoryService(db)
    service.delete(category_id, actor=current_user)
    return success_response(message="Category deleted")


# ===========================
# ADMIN: Collections
# ===========================

@router.get("/admin/collections")
async def admin_list_collections(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: Profile = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    collections, total = service.list_all(page=page, limit=limit)
    items = [_serialize_collection(c) for c in collections]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.post("/admin/collections")
async def admin_create_collection(
    body: CollectionCreate,
    current_user: Profile = Depends(require_permission("products.create")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    col = service.create(body, actor=current_user)
    return success_response(data=_serialize_collection(col), message="Collection created")


@router.patch("/admin/collections/{collection_id}")
async def admin_update_collection(
    collection_id: str,
    body: CollectionUpdate,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    col = service.update(collection_id, body, actor=current_user)
    return success_response(data=_serialize_collection(col), message="Collection updated")


@router.delete("/admin/collections/{collection_id}")
async def admin_delete_collection(
    collection_id: str,
    current_user: Profile = Depends(require_permission("products.delete")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    service.delete(collection_id, actor=current_user)
    return success_response(message="Collection deleted")


@router.post("/admin/collections/{collection_id}/products")
async def admin_add_product_to_collection(
    collection_id: str,
    product_id: str,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    service.add_product(collection_id, product_id, actor=current_user)
    return success_response(message="Product added to collection")


@router.delete("/admin/collections/{collection_id}/products/{product_id}")
async def admin_remove_product_from_collection(
    collection_id: str,
    product_id: str,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = CollectionService(db)
    service.remove_product(collection_id, product_id, actor=current_user)
    return success_response(message="Product removed from collection")


# ===========================
# ADMIN: Products
# ===========================

@router.get("/admin/products")
async def admin_list_products(
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=100),
    current_user: Profile = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    products, total = service.list_admin(search=search, status=status, page=page, limit=limit)
    items = [_serialize_product_detail(p, service) for p in products]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.post("/admin/products")
async def admin_create_product(
    body: ProductCreate,
    current_user: Profile = Depends(require_permission("products.create")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    product = service.create(body, actor=current_user)
    return success_response(
        data=_serialize_product_detail(product, service),
        message="Product created",
    )


@router.get("/admin/products/{product_id}")
async def admin_get_product(
    product_id: str,
    current_user: Profile = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    product = service.get_or_404(product_id)
    return success_response(data=_serialize_product_detail(product, service))


@router.patch("/admin/products/{product_id}")
async def admin_update_product(
    product_id: str,
    body: ProductUpdate,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    product = service.update(product_id, body, actor=current_user)
    return success_response(
        data=_serialize_product_detail(product, service),
        message="Product updated",
    )


@router.delete("/admin/products/{product_id}")
async def admin_delete_product(
    product_id: str,
    current_user: Profile = Depends(require_permission("products.delete")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    service.delete(product_id, actor=current_user)
    return success_response(message="Product deleted")


@router.post("/admin/products/{product_id}/publish")
async def admin_publish_product(
    product_id: str,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    product = service.publish(product_id, actor=current_user)
    return success_response(
        data=_serialize_product_detail(product, service),
        message="Product published",
    )


@router.post("/admin/products/{product_id}/archive")
async def admin_archive_product(
    product_id: str,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = ProductService(db)
    service.archive(product_id, actor=current_user)
    return success_response(message="Product archived")


# ===========================
# ADMIN: Variants
# ===========================

@router.post("/admin/products/{product_id}/variants")
async def admin_create_variant(
    product_id: str,
    body: VariantCreate,
    current_user: Profile = Depends(require_permission("products.create")),
    db: Session = Depends(get_db),
) -> dict:
    # Verify product exists
    prod_service = ProductService(db)
    prod_service.get_or_404(product_id)  # validates product exists

    service = VariantService(db)
    variant = service.create(product_id, body, actor=current_user)
    return success_response(
        data={
            "id": variant.id,
            "product_id": variant.product_id,
            "sku": variant.sku,
            "size": variant.size,
            "color": variant.color,
            "color_hex": variant.color_hex,
            "price": float(variant.price),
            "stock_quantity": variant.stock_quantity,
            "reserved_quantity": variant.reserved_quantity,
            "available_quantity": variant.available_quantity,
            "is_active": variant.is_active,
        },
        message="Variant created",
    )


@router.patch("/admin/variants/{variant_id}")
async def admin_update_variant(
    variant_id: str,
    body: VariantUpdate,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = VariantService(db)
    service.update(variant_id, body, actor=current_user)
    return success_response(message="Variant updated")


# ===========================
# ADMIN: Inventory
# ===========================

@router.post("/admin/inventory/{variant_id}/adjust")
async def admin_adjust_inventory(
    variant_id: str,
    body: InventoryAdjustRequest,
    current_user: Profile = Depends(require_permission("inventory.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = VariantService(db)
    variant = service.adjust_inventory(
        variant_id,
        quantity=body.quantity,
        notes=body.notes,
        actor=current_user,
    )
    return success_response(
        data={
            "variant_id": variant.id,
            "sku": variant.sku,
            "stock_quantity": variant.stock_quantity,
            "available_quantity": variant.available_quantity,
        },
        message="Inventory adjusted",
    )


@router.get("/admin/inventory/low-stock")
async def admin_list_low_stock(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: Profile = Depends(require_permission("inventory.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = VariantService(db)
    variants = service.list_low_stock(limit=limit)
    items = [
        {
            "variant_id": v.id,
            "product_id": v.product_id,
            "product_name": v.product.name if v.product else None,
            "sku": v.sku,
            "size": v.size,
            "color": v.color,
            "stock_quantity": v.stock_quantity,
            "reserved_quantity": v.reserved_quantity,
            "available_quantity": v.available_quantity,
            "low_stock_threshold": v.low_stock_threshold,
        }
        for v in variants
    ]
    return success_response(data=items)
