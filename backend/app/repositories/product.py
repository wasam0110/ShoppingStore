"""
Product repository — all database access for the product catalog.
Services call these methods; no raw SQL in routers.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.product import (
    Category,
    Collection,
    CollectionProduct,
    InventoryTransaction,
    Product,
    ProductImage,
    ProductVariant,
)


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, category_id: str) -> Category | None:
        return self.db.query(Category).filter(Category.id == category_id).first()

    def get_by_slug(self, slug: str) -> Category | None:
        return self.db.query(Category).filter(Category.slug == slug).first()

    def list_active(self) -> list[Category]:
        return (
            self.db.query(Category)
            .filter(Category.is_active)
            .order_by(Category.position, Category.name)
            .all()
        )

    def list_all(self, page: int = 1, limit: int = 50) -> tuple[list[Category], int]:
        q = self.db.query(Category)
        total = q.count()
        items = q.order_by(Category.position, Category.name).offset((page - 1) * limit).limit(limit).all()
        return items, total

    def create(self, data: dict) -> Category:
        category = Category(id=str(uuid.uuid4()), **data)
        self.db.add(category)
        self.db.flush()
        return category

    def update(self, category: Category, data: dict) -> Category:
        for key, value in data.items():
            setattr(category, key, value)
        self.db.flush()
        return category

    def delete(self, category: Category) -> None:
        self.db.delete(category)
        self.db.flush()

    def count_products(self, category_id: str) -> int:
        return (
            self.db.query(func.count(Product.id))
            .filter(Product.category_id == category_id, Product.status == "published")
            .scalar()
            or 0
        )

    def slug_exists(self, slug: str, exclude_id: str | None = None) -> bool:
        q = self.db.query(Category.id).filter(Category.slug == slug)
        if exclude_id:
            q = q.filter(Category.id != exclude_id)
        return q.first() is not None


class CollectionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, collection_id: str) -> Collection | None:
        return self.db.query(Collection).filter(Collection.id == collection_id).first()

    def get_by_slug(self, slug: str) -> Collection | None:
        return self.db.query(Collection).filter(Collection.slug == slug).first()

    def list_active(self) -> list[Collection]:
        return (
            self.db.query(Collection)
            .filter(Collection.is_active)
            .order_by(Collection.position, Collection.name)
            .all()
        )

    def list_all(self, page: int = 1, limit: int = 50) -> tuple[list[Collection], int]:
        q = self.db.query(Collection)
        total = q.count()
        items = q.order_by(Collection.position, Collection.name).offset((page - 1) * limit).limit(limit).all()
        return items, total

    def create(self, data: dict) -> Collection:
        collection = Collection(id=str(uuid.uuid4()), **data)
        self.db.add(collection)
        self.db.flush()
        return collection

    def update(self, collection: Collection, data: dict) -> Collection:
        for key, value in data.items():
            setattr(collection, key, value)
        self.db.flush()
        return collection

    def delete(self, collection: Collection) -> None:
        self.db.delete(collection)
        self.db.flush()

    def add_product(self, collection_id: str, product_id: str, position: int = 0) -> None:
        existing = (
            self.db.query(CollectionProduct)
            .filter(
                CollectionProduct.collection_id == collection_id,
                CollectionProduct.product_id == product_id,
            )
            .first()
        )
        if not existing:
            cp = CollectionProduct(
                id=str(uuid.uuid4()),
                collection_id=collection_id,
                product_id=product_id,
                position=position,
            )
            self.db.add(cp)
            self.db.flush()

    def remove_product(self, collection_id: str, product_id: str) -> bool:
        cp = (
            self.db.query(CollectionProduct)
            .filter(
                CollectionProduct.collection_id == collection_id,
                CollectionProduct.product_id == product_id,
            )
            .first()
        )
        if cp:
            self.db.delete(cp)
            self.db.flush()
            return True
        return False

    def count_products(self, collection_id: str) -> int:
        return (
            self.db.query(func.count(CollectionProduct.id))
            .join(Product, CollectionProduct.product_id == Product.id)
            .filter(
                CollectionProduct.collection_id == collection_id,
                Product.status == "published",
            )
            .scalar()
            or 0
        )

    def slug_exists(self, slug: str, exclude_id: str | None = None) -> bool:
        q = self.db.query(Collection.id).filter(Collection.slug == slug)
        if exclude_id:
            q = q.filter(Collection.id != exclude_id)
        return q.first() is not None


class ProductRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, product_id: str, load_relations: bool = True) -> Product | None:
        q = self.db.query(Product).filter(Product.id == product_id)
        if load_relations:
            q = q.options(
                joinedload(Product.variants),
                joinedload(Product.images),
                joinedload(Product.category),
            )
        return q.first()

    def get_by_slug(self, slug: str) -> Product | None:
        return (
            self.db.query(Product)
            .options(
                joinedload(Product.variants),
                joinedload(Product.images),
                joinedload(Product.category),
            )
            .filter(Product.slug == slug)
            .first()
        )

    def get_by_sku(self, sku: str) -> Product | None:
        return self.db.query(Product).filter(Product.sku == sku).first()

    def slug_exists(self, slug: str, exclude_id: str | None = None) -> bool:
        q = self.db.query(Product.id).filter(Product.slug == slug)
        if exclude_id:
            q = q.filter(Product.id != exclude_id)
        return q.first() is not None

    def sku_exists(self, sku: str, exclude_id: str | None = None) -> bool:
        q = self.db.query(Product.id).filter(Product.sku == sku)
        if exclude_id:
            q = q.filter(Product.id != exclude_id)
        return q.first() is not None

    def list_published(
        self,
        *,
        category_id: str | None = None,
        collection_id: str | None = None,
        gender: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        sizes: list[str] | None = None,
        colors: list[str] | None = None,
        in_stock_only: bool = False,
        search: str | None = None,
        sort: str = "newest",
        page: int = 1,
        limit: int = 24,
    ) -> tuple[list[Product], int]:
        q = self.db.query(Product).filter(Product.status == "published")

        if category_id:
            q = q.filter(Product.category_id == category_id)

        if collection_id:
            q = q.join(
                CollectionProduct,
                CollectionProduct.product_id == Product.id,
            ).filter(CollectionProduct.collection_id == collection_id)

        if gender:
            q = q.filter(Product.gender == gender)

        if min_price is not None:
            q = q.filter(Product.price >= min_price)
        if max_price is not None:
            q = q.filter(Product.price <= max_price)

        if sizes:
            q = q.join(ProductVariant, ProductVariant.product_id == Product.id).filter(
                ProductVariant.size.in_(sizes), ProductVariant.is_active
            ).distinct()

        if colors:
            q = q.join(ProductVariant, ProductVariant.product_id == Product.id).filter(
                ProductVariant.color.in_(colors), ProductVariant.is_active
            ).distinct()

        if in_stock_only:
            q = q.join(ProductVariant, ProductVariant.product_id == Product.id).filter(
                ProductVariant.stock_quantity > ProductVariant.reserved_quantity,
                ProductVariant.is_active,
            ).distinct()

        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    Product.name.ilike(like),
                    Product.description.ilike(like),
                    Product.sku.ilike(like),
                )
            )

        # Sorting
        if sort == "price_asc":
            q = q.order_by(Product.price.asc())
        elif sort == "price_desc":
            q = q.order_by(Product.price.desc())
        elif sort == "popular":
            q = q.order_by(Product.is_featured.desc(), Product.created_at.desc())
        else:  # newest
            q = q.order_by(Product.created_at.desc())

        total = q.count()
        items = q.offset((page - 1) * limit).limit(limit).all()
        return items, total

    def list_admin(
        self,
        search: str | None = None,
        status: str | None = None,
        page: int = 1,
        limit: int = 24,
    ) -> tuple[list[Product], int]:
        q = self.db.query(Product)

        if status:
            q = q.filter(Product.status == status)

        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(Product.name.ilike(like), Product.sku.ilike(like))
            )

        total = q.count()
        items = (
            q.order_by(Product.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return items, total

    def list_featured(self, limit: int = 8) -> list[Product]:
        return (
            self.db.query(Product)
            .filter(Product.status == "published", Product.is_featured)
            .options(joinedload(Product.images), joinedload(Product.variants))
            .order_by(Product.created_at.desc())
            .limit(limit)
            .all()
        )

    def list_new_arrivals(self, limit: int = 8) -> list[Product]:
        return (
            self.db.query(Product)
            .filter(Product.status == "published")
            .options(joinedload(Product.images), joinedload(Product.variants))
            .order_by(Product.created_at.desc())
            .limit(limit)
            .all()
        )

    def list_sale(self, limit: int = 24, page: int = 1) -> tuple[list[Product], int]:
        q = (
            self.db.query(Product)
            .filter(
                Product.status == "published",
                Product.compare_at_price.isnot(None),
                Product.compare_at_price > Product.price,
            )
        )
        total = q.count()
        items = q.order_by(Product.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
        return items, total

    def create(self, data: dict) -> Product:
        product = Product(id=str(uuid.uuid4()), status="draft", **data)
        self.db.add(product)
        self.db.flush()
        return product

    def update(self, product: Product, data: dict) -> Product:
        for key, value in data.items():
            setattr(product, key, value)
        self.db.flush()
        return product

    def set_status(self, product: Product, status: str) -> Product:
        product.status = status
        self.db.flush()
        return product

    def add_image(self, product_id: str, url: str, alt_text: str | None, position: int, is_primary: bool) -> ProductImage:
        image = ProductImage(
            id=str(uuid.uuid4()),
            product_id=product_id,
            url=url,
            alt_text=alt_text,
            position=position,
            is_primary=is_primary,
        )
        self.db.add(image)
        self.db.flush()
        return image

    def delete_image(self, image_id: str, product_id: str) -> bool:
        image = (
            self.db.query(ProductImage)
            .filter(ProductImage.id == image_id, ProductImage.product_id == product_id)
            .first()
        )
        if image:
            self.db.delete(image)
            self.db.flush()
            return True
        return False

    def get_average_rating(self, product_id: str) -> tuple[float | None, int]:
        from app.models.commerce import Review
        result = (
            self.db.query(func.avg(Review.rating), func.count(Review.id))
            .filter(Review.product_id == product_id, Review.is_approved)
            .first()
        )
        avg, count = result
        return (float(round(avg, 1)) if avg else None), (count or 0)

    def get_collection_ids(self, product_id: str) -> list[str]:
        rows = (
            self.db.query(CollectionProduct.collection_id)
            .filter(CollectionProduct.product_id == product_id)
            .all()
        )
        return [r.collection_id for r in rows]


class VariantRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, variant_id: str) -> ProductVariant | None:
        return self.db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()

    def get_by_sku(self, sku: str) -> ProductVariant | None:
        return self.db.query(ProductVariant).filter(ProductVariant.sku == sku).first()

    def list_for_product(self, product_id: str, active_only: bool = True) -> list[ProductVariant]:
        q = self.db.query(ProductVariant).filter(ProductVariant.product_id == product_id)
        if active_only:
            q = q.filter(ProductVariant.is_active)
        return q.order_by(ProductVariant.size, ProductVariant.color).all()

    def create(self, product_id: str, data: dict) -> ProductVariant:
        variant = ProductVariant(
            id=str(uuid.uuid4()),
            product_id=product_id,
            reserved_quantity=0,
            **data,
        )
        self.db.add(variant)
        self.db.flush()
        return variant

    def update(self, variant: ProductVariant, data: dict) -> ProductVariant:
        for key, value in data.items():
            if key not in ("stock_quantity", "reserved_quantity"):  # inventory-only fields
                setattr(variant, key, value)
        self.db.flush()
        return variant

    def sku_exists(self, sku: str, exclude_id: str | None = None) -> bool:
        q = self.db.query(ProductVariant.id).filter(ProductVariant.sku == sku)
        if exclude_id:
            q = q.filter(ProductVariant.id != exclude_id)
        return q.first() is not None

    def list_low_stock(self, limit: int = 50) -> list[ProductVariant]:
        """Return active variants where available stock <= low_stock_threshold."""
        return (
            self.db.query(ProductVariant)
            .filter(
                ProductVariant.is_active,
                ProductVariant.stock_quantity - ProductVariant.reserved_quantity
                <= ProductVariant.low_stock_threshold,
                ProductVariant.stock_quantity - ProductVariant.reserved_quantity >= 0,
            )
            .options(joinedload(ProductVariant.product))
            .order_by(
                (ProductVariant.stock_quantity - ProductVariant.reserved_quantity).asc()
            )
            .limit(limit)
            .all()
        )

    def record_inventory_transaction(
        self,
        variant: ProductVariant,
        tx_type: str,
        quantity: int,
        reference_type: str | None = None,
        reference_id: str | None = None,
        notes: str | None = None,
        performed_by: str | None = None,
    ) -> InventoryTransaction:
        stock_before = variant.stock_quantity
        stock_after = stock_before + quantity

        tx = InventoryTransaction(
            id=str(uuid.uuid4()),
            variant_id=variant.id,
            type=tx_type,
            quantity=quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            reference_type=reference_type,
            reference_id=reference_id,
            notes=notes,
            performed_by=performed_by,
        )
        self.db.add(tx)
        variant.stock_quantity = stock_after
        self.db.flush()
        return tx
