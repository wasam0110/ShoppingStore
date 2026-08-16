"""
Product catalog service — business logic for products, variants, categories, collections.
All mutations go through here; repositories handle the DB calls.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.logging import get_logger
from app.models.auth import Profile
from app.models.product import Category, Collection, Product, ProductVariant
from app.repositories.product import (
    CategoryRepository,
    CollectionRepository,
    ProductRepository,
    VariantRepository,
)
from app.schemas.product import (
    CategoryCreate,
    CategoryUpdate,
    CollectionCreate,
    CollectionUpdate,
    ProductCreate,
    ProductUpdate,
    VariantCreate,
    VariantUpdate,
)
from app.services.audit import AuditService

logger = get_logger(__name__)


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CategoryRepository(db)
        self.audit = AuditService(db)

    def get_or_404(self, category_id: str) -> Category:
        cat = self.repo.get_by_id(category_id)
        if not cat:
            raise NotFoundError("Category", category_id)
        return cat

    def get_by_slug_or_404(self, slug: str) -> Category:
        cat = self.repo.get_by_slug(slug)
        if not cat:
            raise NotFoundError("Category", slug)
        return cat

    def list_active(self) -> list[Category]:
        return self.repo.list_active()

    def list_all(self, page: int = 1, limit: int = 50):
        return self.repo.list_all(page=page, limit=limit)

    def create(self, data: CategoryCreate, actor: Profile) -> Category:
        if self.repo.slug_exists(data.slug):
            raise ConflictError(f"Slug '{data.slug}' already taken", "SLUG_CONFLICT")

        if data.parent_id:
            parent = self.repo.get_by_id(data.parent_id)
            if not parent:
                raise NotFoundError("Parent category", data.parent_id)

        category = self.repo.create(data.model_dump())
        self.audit.log_action(
            action="category_created",
            resource="category",
            actor=actor,
            resource_id=category.id,
            details={"name": category.name, "slug": category.slug},
        )
        self.db.commit()
        self.db.refresh(category)
        return category

    def update(self, category_id: str, data: CategoryUpdate, actor: Profile) -> Category:
        category = self.get_or_404(category_id)

        updates = data.model_dump(exclude_unset=True)
        if "slug" in updates and self.repo.slug_exists(updates["slug"], exclude_id=category_id):
            raise ConflictError(f"Slug '{updates['slug']}' already taken", "SLUG_CONFLICT")

        category = self.repo.update(category, updates)
        self.audit.log_action(
            action="category_updated",
            resource="category",
            actor=actor,
            resource_id=category_id,
            details=updates,
        )
        self.db.commit()
        self.db.refresh(category)
        return category

    def delete(self, category_id: str, actor: Profile) -> None:
        category = self.get_or_404(category_id)
        # Unlink products (they'll keep category_id as NULL)
        self.repo.delete(category)
        self.audit.log_action(
            action="category_deleted",
            resource="category",
            actor=actor,
            resource_id=category_id,
            details={"name": category.name},
        )
        self.db.commit()


class CollectionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CollectionRepository(db)
        self.audit = AuditService(db)

    def get_or_404(self, collection_id: str) -> Collection:
        col = self.repo.get_by_id(collection_id)
        if not col:
            raise NotFoundError("Collection", collection_id)
        return col

    def get_by_slug_or_404(self, slug: str) -> Collection:
        col = self.repo.get_by_slug(slug)
        if not col:
            raise NotFoundError("Collection", slug)
        return col

    def list_active(self) -> list[Collection]:
        return self.repo.list_active()

    def list_all(self, page: int = 1, limit: int = 50):
        return self.repo.list_all(page=page, limit=limit)

    def create(self, data: CollectionCreate, actor: Profile) -> Collection:
        if self.repo.slug_exists(data.slug):
            raise ConflictError(f"Slug '{data.slug}' already taken", "SLUG_CONFLICT")

        collection = self.repo.create(data.model_dump())
        self.audit.log_action(
            action="collection_created",
            resource="collection",
            actor=actor,
            resource_id=collection.id,
            details={"name": collection.name},
        )
        self.db.commit()
        self.db.refresh(collection)
        return collection

    def update(self, collection_id: str, data: CollectionUpdate, actor: Profile) -> Collection:
        collection = self.get_or_404(collection_id)
        updates = data.model_dump(exclude_unset=True)

        if "slug" in updates and self.repo.slug_exists(updates["slug"], exclude_id=collection_id):
            raise ConflictError(f"Slug '{updates['slug']}' already taken", "SLUG_CONFLICT")

        collection = self.repo.update(collection, updates)
        self.audit.log_action(
            action="collection_updated",
            resource="collection",
            actor=actor,
            resource_id=collection_id,
            details=updates,
        )
        self.db.commit()
        self.db.refresh(collection)
        return collection

    def delete(self, collection_id: str, actor: Profile) -> None:
        collection = self.get_or_404(collection_id)
        self.repo.delete(collection)
        self.audit.log_action(
            action="collection_deleted",
            resource="collection",
            actor=actor,
            resource_id=collection_id,
        )
        self.db.commit()

    def add_product(self, collection_id: str, product_id: str, actor: Profile) -> None:
        self.get_or_404(collection_id)
        self.repo.add_product(collection_id, product_id)
        self.db.commit()

    def remove_product(self, collection_id: str, product_id: str, actor: Profile) -> None:
        self.get_or_404(collection_id)
        self.repo.remove_product(collection_id, product_id)
        self.db.commit()


class ProductService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProductRepository(db)
        self.variant_repo = VariantRepository(db)
        self.audit = AuditService(db)

    def get_or_404(self, product_id: str) -> Product:
        product = self.repo.get_by_id(product_id)
        if not product:
            raise NotFoundError("Product", product_id)
        return product

    def get_published_or_404(self, product_id: str) -> Product:
        product = self.get_or_404(product_id)
        if product.status != "published":
            raise NotFoundError("Product", product_id)
        return product

    def get_by_slug_or_404(self, slug: str) -> Product:
        product = self.repo.get_by_slug(slug)
        if not product:
            raise NotFoundError("Product", slug)
        return product

    def list_published(self, **kwargs) -> tuple[list[Product], int]:
        return self.repo.list_published(**kwargs)

    def list_admin(self, **kwargs) -> tuple[list[Product], int]:
        return self.repo.list_admin(**kwargs)

    def list_featured(self, limit: int = 8) -> list[Product]:
        return self.repo.list_featured(limit)

    def list_new_arrivals(self, limit: int = 8) -> list[Product]:
        return self.repo.list_new_arrivals(limit)

    def list_sale(self, page: int = 1, limit: int = 24) -> tuple[list[Product], int]:
        return self.repo.list_sale(limit=limit, page=page)

    def create(self, data: ProductCreate, actor: Profile) -> Product:
        if self.repo.slug_exists(data.slug):
            raise ConflictError(f"Slug '{data.slug}' already taken", "SLUG_CONFLICT")
        if self.repo.sku_exists(data.sku):
            raise ConflictError(f"SKU '{data.sku}' already exists", "SKU_CONFLICT")

        variants_data = data.variants
        product_data = data.model_dump(exclude={"variants"})
        product = self.repo.create(product_data)

        for v in variants_data:
            if self.variant_repo.sku_exists(v.sku):
                raise ConflictError(f"Variant SKU '{v.sku}' already exists", "SKU_CONFLICT")
            self.variant_repo.create(product.id, v.model_dump())

        self.audit.log_action(
            action="product_created",
            resource="product",
            actor=actor,
            resource_id=product.id,
            details={"name": product.name, "sku": product.sku},
        )
        self.db.commit()
        self.db.refresh(product)
        return product

    def update(self, product_id: str, data: ProductUpdate, actor: Profile) -> Product:
        product = self.get_or_404(product_id)
        updates = data.model_dump(exclude_unset=True)

        if "slug" in updates and self.repo.slug_exists(updates["slug"], exclude_id=product_id):
            raise ConflictError(f"Slug '{updates['slug']}' already taken", "SLUG_CONFLICT")
        if "sku" in updates and self.repo.sku_exists(updates["sku"], exclude_id=product_id):
            raise ConflictError(f"SKU '{updates['sku']}' already exists", "SKU_CONFLICT")

        product = self.repo.update(product, updates)
        self.audit.log_action(
            action="product_updated",
            resource="product",
            actor=actor,
            resource_id=product_id,
            details=updates,
        )
        self.db.commit()
        self.db.refresh(product)
        return product

    def publish(self, product_id: str, actor: Profile) -> Product:
        product = self.get_or_404(product_id)
        if not product.variants:
            raise ValidationError("Product must have at least one variant before publishing")
        product = self.repo.set_status(product, "published")
        self.audit.log_action("product_published", "product", actor, product_id)
        self.db.commit()
        self.db.refresh(product)
        return product

    def archive(self, product_id: str, actor: Profile) -> Product:
        product = self.get_or_404(product_id)
        product = self.repo.set_status(product, "archived")
        self.audit.log_action("product_archived", "product", actor, product_id)
        self.db.commit()
        self.db.refresh(product)
        return product

    def delete(self, product_id: str, actor: Profile) -> None:
        product = self.get_or_404(product_id)
        if product.status == "published":
            raise ValidationError("Cannot delete a published product. Archive it first.")
        self.db.delete(product)
        self.audit.log_action("product_deleted", "product", actor, product_id, details={"name": product.name})
        self.db.commit()

    def get_detail_data(self, product: Product) -> dict:
        """Build complete product detail including computed fields."""
        avg_rating, review_count = self.repo.get_average_rating(product.id)
        return {
            "average_rating": avg_rating,
            "review_count": review_count,
        }


class VariantService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = VariantRepository(db)
        self.audit = AuditService(db)

    def get_or_404(self, variant_id: str) -> ProductVariant:
        v = self.repo.get_by_id(variant_id)
        if not v:
            raise NotFoundError("Variant", variant_id)
        return v

    def create(self, product_id: str, data: VariantCreate, actor: Profile) -> ProductVariant:
        if self.repo.sku_exists(data.sku):
            raise ConflictError(f"SKU '{data.sku}' already exists", "SKU_CONFLICT")

        variant = self.repo.create(product_id, data.model_dump())

        # Record initial stock as a purchase transaction if stock > 0
        if variant.stock_quantity > 0:
            self.repo.record_inventory_transaction(
                variant,
                tx_type="purchase",
                quantity=variant.stock_quantity,
                notes="Initial stock",
                performed_by=actor.id,
            )
            # reset since record_inventory_transaction already adds to stock
            variant.stock_quantity = data.stock_quantity
            self.db.flush()

        self.audit.log_action(
            "inventory_updated",
            "variant",
            actor,
            variant.id,
            details={"sku": variant.sku, "initial_stock": data.stock_quantity},
        )
        self.db.commit()
        self.db.refresh(variant)
        return variant

    def update(self, variant_id: str, data: VariantUpdate, actor: Profile) -> ProductVariant:
        variant = self.get_or_404(variant_id)
        updates = data.model_dump(exclude_unset=True)

        if "sku" in updates and self.repo.sku_exists(updates["sku"], exclude_id=variant_id):
            raise ConflictError(f"SKU '{updates['sku']}' already exists", "SKU_CONFLICT")

        variant = self.repo.update(variant, updates)
        self.db.commit()
        self.db.refresh(variant)
        return variant

    def adjust_inventory(
        self,
        variant_id: str,
        quantity: int,
        notes: str | None,
        actor: Profile,
    ) -> ProductVariant:
        """Admin inventory adjustment. Can be positive (add) or negative (remove)."""
        variant = self.get_or_404(variant_id)

        new_stock = variant.stock_quantity + quantity
        if new_stock < 0:
            raise ValidationError(
                f"Adjustment would result in negative stock ({new_stock}). "
                f"Current stock: {variant.stock_quantity}"
            )

        self.repo.record_inventory_transaction(
            variant,
            tx_type="adjustment",
            quantity=quantity,
            notes=notes,
            performed_by=actor.id,
        )
        self.audit.log_action(
            "inventory_updated",
            "variant",
            actor,
            variant_id,
            details={
                "type": "adjustment",
                "quantity": quantity,
                "stock_after": variant.stock_quantity,
            },
        )
        self.db.commit()
        self.db.refresh(variant)
        return variant

    def list_low_stock(self, limit: int = 50) -> list[ProductVariant]:
        return self.repo.list_low_stock(limit)
