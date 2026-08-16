"""
Import all models here so Alembic autogenerate can detect them.
All models must be imported before create_all() or alembic revision --autogenerate.
"""

from app.models.base import BaseModel  # noqa: F401
from app.models.auth import Profile, Role, Permission, UserRole, RolePermission  # noqa: F401
from app.models.product import (  # noqa: F401
    Category, Collection, Product, ProductVariant,
    ProductImage, CollectionProduct, InventoryTransaction,
)
from app.models.cart import Cart, CartItem, Wishlist, WishlistItem  # noqa: F401
from app.models.address import Address  # noqa: F401
from app.models.order import (  # noqa: F401
    ShippingMethod, ShippingZone, ShippingRate,
    Order, OrderItem, Payment, Shipment,
)
from app.models.commerce import (  # noqa: F401
    Coupon, CouponUsage, Return, ReturnItem, ReturnEvent,
    Review, Notification,
)
from app.models.cms import (  # noqa: F401
    Page, HomepageSection, Banner, FAQ, SizeGuide,
    AuditLog, SecurityEvent, AnalyticsEvent,
    StoreSetting, TaxRate,
)

__all__ = [
    "BaseModel",
    "Profile", "Role", "Permission", "UserRole", "RolePermission",
    "Category", "Collection", "Product", "ProductVariant",
    "ProductImage", "CollectionProduct", "InventoryTransaction",
    "Cart", "CartItem", "Wishlist", "WishlistItem",
    "Address",
    "ShippingMethod", "ShippingZone", "ShippingRate",
    "Order", "OrderItem", "Payment", "Shipment",
    "Coupon", "CouponUsage", "Return", "ReturnItem", "ReturnEvent",
    "Review", "Notification",
    "Page", "HomepageSection", "Banner", "FAQ", "SizeGuide",
    "AuditLog", "SecurityEvent", "AnalyticsEvent",
    "StoreSetting", "TaxRate",
]
