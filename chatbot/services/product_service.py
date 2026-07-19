from typing import Dict, Any, List, Optional
from chatbot.models import Product

class ProductService:
    @staticmethod
    def get_products_from_context(session_context: Dict[str, Any]) -> List[Product]:
        """Parse products list from the session context passed by the frontend."""
        products_data = session_context.get("products") or []
        products = []
        for p in products_data:
            if isinstance(p, dict):
                try:
                    products.append(Product.from_dict(p))
                except Exception:
                    pass
        return products

    @classmethod
    def answer_product_question(cls, query: str, session_context: Dict[str, Any]) -> str:
        """
        Search for matching products based on user query tokens and answer questions
        about catalog specifications, stock, warranty, and pricing.
        """
        products = cls.get_products_from_context(session_context)
        query_lower = query.lower()

        # Find best matched product in catalog
        matched_products: List[Product] = []
        for p in products:
            if p.name.lower() in query_lower or query_lower in p.name.lower() or p.category.lower() in query_lower:
                matched_products.append(p)

        if not matched_products:
            # Try splitting query into keywords
            keywords = [k for k in query_lower.split() if len(k) > 3]
            for p in products:
                if any(k in p.name.lower() or k in p.description.lower() for k in keywords):
                    if p not in matched_products:
                        matched_products.append(p)

        if not matched_products:
            # Fallback general product info response
            categories = list(set(p.category for p in products))
            cat_list = ", ".join(categories) if categories else "Gaming, Audio, Wearables, Bags, Lifestyle Accessories"
            return (
                "🛍️ **OGhaitong Premium Catalog**\n\n"
                "We develop tournament-grade gaming and audiophile gear. Our primary categories include:\n"
                f"• {cat_list}\n\n"
                "• **Warranty:** All gear includes a **1-Year Limited Brand Warranty**.\n"
                "• **Stock:** Our stock is updated live. Items marked as 'Out of Stock' can be set for instant restock email notifications on their respective pages.\n\n"
                "To ask about a *specific* product, please write its name (e.g. *\"AeroGlide\"* or *\"Vanguard watch\"*) and I will fetch its full live specs!"
            )

        # Highlight the primary matched product
        primary = matched_products[0]
        stock_status = f"🟢 **In Stock** ({primary.stock} units remaining)" if primary.stock > 0 else "🔴 **Out Of Stock** (Restock arriving in 10 days)"
        
        reply = (
            f"🎯 **Product Details: {primary.name}**\n\n"
            f"• **Category:** {primary.category}\n"
            f"• **Live Price:** **₹{primary.price:,.2f}**\n"
            f"• **Availability:** {stock_status}\n"
            f"• **Warranty Protection:** {primary.warranty or '1 Year brand warranty coverage'}\n"
            f"• **Return / Exchange Policy:** {primary.return_policy or '14-day hassle-free return window'}\n\n"
            f"📝 **Description:** *{primary.description}*\n"
        )

        if len(matched_products) > 1:
            other_names = ", ".join(f"*{p.name}*" for p in matched_products[1:4])
            reply += f"\n\n*Similar items you might be interested in:* {other_names}"

        return reply
