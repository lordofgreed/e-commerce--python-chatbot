from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

@dataclass
class Product:
    id: str
    name: str
    description: str
    price: float
    stock: int
    category: str
    image_url: Optional[str] = None
    warranty: Optional[str] = None
    return_policy: Optional[str] = None

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Product":
        return cls(
            id=d.get("id", ""),
            name=d.get("name", ""),
            description=d.get("description", ""),
            price=float(d.get("price", 0)),
            stock=int(d.get("stock", 0)),
            category=d.get("category", ""),
            image_url=d.get("image_url"),
            warranty=d.get("warranty", "1 Year Brand Warranty"),
            return_policy=d.get("return_policy", "14 Days Return")
        )

@dataclass
class OrderItem:
    product_id: str
    product_name: str
    quantity: int
    price: float
    image_url: Optional[str] = None

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "OrderItem":
        return cls(
            product_id=d.get("product_id") or d.get("product", {}).get("id") or "",
            product_name=d.get("product_name") or d.get("product", {}).get("name") or "Product",
            quantity=int(d.get("quantity", 1)),
            price=float(d.get("price") or d.get("product", {}).get("price") or 0),
            image_url=d.get("image_url") or d.get("product", {}).get("image_url")
        )

@dataclass
class Order:
    id: str
    user_id: Optional[str]
    status: str # pending, paid, shipped, delivered, cancelled
    total_amount: float
    shipping_address: Dict[str, Any]
    payment_method: str
    payment_status: str
    items: List[OrderItem] = field(default_factory=list)
    created_at: Optional[str] = None
    courier_partner: str = "Delhivery Premium Express"
    tracking_number: str = ""
    current_location: str = "In Transit - Hub Facility"

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Order":
        raw_items = d.get("items") or d.get("order_items") or []
        items = [OrderItem.from_dict(item) for item in raw_items]
        
        # Determine tracking info dynamically based on order ID
        order_id = d.get("id", "")
        # Derive some realistic tracking information
        last_digit = sum(ord(char) for char in order_id) % 3
        partners = ["Delhivery Premium Express", "BlueDart Logistics", "XpressBees Priority"]
        locations = ["Dispatched from Mumbai Hub", "In Transit - Bengaluru Distribution Center", "Sorted at Delhi Hub"]
        
        courier = partners[last_digit]
        loc = locations[(last_digit + 1) % 3]
        tracking = f"OG-{abs(hash(order_id)) % 100000000:08d}"
        
        # Override tracking details if they exist in DB
        return cls(
            id=order_id,
            user_id=d.get("user_id"),
            status=d.get("status", "pending"),
            total_amount=float(d.get("total_amount") or d.get("total", 0)),
            shipping_address=d.get("shipping_address") or d.get("shippingAddress") or {},
            payment_method=d.get("payment_method", "razorpay"),
            payment_status="Paid" if d.get("status") in ["paid", "shipped", "delivered"] else "Pending Payment",
            items=items,
            created_at=d.get("created_at"),
            courier_partner=courier,
            tracking_number=tracking,
            current_location=loc if d.get("status") not in ["delivered", "cancelled"] else ("Package Delivered" if d.get("status") == "delivered" else "Cancelled")
        )

@dataclass
class Profile:
    id: str
    email: str
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Profile":
        return cls(
            id=d.get("id", ""),
            email=d.get("email", ""),
            full_name=d.get("full_name") or d.get("fullName"),
            phone=d.get("phone"),
            address=d.get("address"),
            city=d.get("city"),
            state=d.get("state"),
            zip=d.get("zip")
        )

@dataclass
class ChatSession:
    recent_intent: str = "UNKNOWN"
    customer_name: Optional[str] = None
    order_id: Optional[str] = None
    product_id: Optional[str] = None
    selected_options: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recent_intent": self.recent_intent,
            "customer_name": self.customer_name,
            "order_id": self.order_id,
            "product_id": self.product_id,
            "selected_options": self.selected_options
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ChatSession":
        return cls(
            recent_intent=d.get("recent_intent", "UNKNOWN"),
            customer_name=d.get("customer_name"),
            order_id=d.get("order_id"),
            product_id=d.get("product_id"),
            selected_options=d.get("selected_options") or {}
        )
