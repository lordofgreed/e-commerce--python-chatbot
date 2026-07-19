import re
from typing import Dict, Any, List, Optional, Tuple
from chatbot.models import Product
from chatbot.logger import logger

class ProductService:
    @staticmethod
    def get_products_from_context(session_context: Dict[str, Any]) -> List[Product]:
        """Parse products list from Firebase Firestore, falling back to session context."""
        from chatbot.services.firebase_service import FirebaseService
        
        products_data = []
        try:
            # Try loading from Firestore first as primary live database source
            firebase_products = FirebaseService.get_products()
            if firebase_products:
                products_data = firebase_products
                logger.info(f"Loaded {len(products_data)} live products from Firebase Firestore.")
        except Exception as e:
            logger.warn(f"Failed to query products from Firestore: {e}. Falling back to session context.")

        if not products_data:
            products_data = session_context.get("products") or []
            if products_data:
                logger.info(f"Loaded {len(products_data)} fallback products from frontend session context.")

        products = []
        for p in products_data:
            if isinstance(p, dict):
                try:
                    products.append(Product.from_dict(p))
                except Exception:
                    pass
        return products

    @classmethod
    def parse_budget_and_category(cls, query: str) -> Tuple[Optional[float], Optional[str]]:
        """
        Parses budget limits (e.g., 'under 1000', 'below 500') and categories
        from natural language queries.
        """
        query_lower = query.lower()
        max_price: Optional[float] = None
        category: Optional[str] = None

        # Look for numbers in the query (3 to 6 digits)
        prices = re.findall(r'\b(?:under|below|less than|max|maximum|₹)?\s*(\d{3,6})\b', query_lower)
        if prices:
            # Pick the most logical price (usually the first matching number)
            try:
                max_price = float(prices[0])
            except ValueError:
                pass

        # Keywords mapping to catalog categories
        # Catalog categories: 'Smartphones', 'Audio', 'Laptops', 'Gaming', 'Smart Watches', 'Cameras', 'Accessories', 'Home Appliances'
        cat_keywords = {
            "Smartphones": ["phone", "smartphone", "mobile", "iphone", "samsung", "oneplus", "galaxy"],
            "Audio": ["audio", "headphone", "earbud", "speaker", "sound", "music", "airpods", "sony", "jbl"],
            "Laptops": ["laptop", "computer", "macbook", "xps", "dell"],
            "Gaming": ["gaming", "ps5", "playstation", "mouse", "razer", "console"],
            "Smart Watches": ["watch", "smartwatch", "wearable", "apple watch", "galaxy watch"],
            "Cameras": ["camera", "cameras", "dslr", "mirrorless", "fujifilm", "dji"],
            "Accessories": ["accessory", "accessories", "keyboard", "keychron", "power bank", "anker"],
            "Home Appliances": ["appliance", "appliances", "vacuum", "dyson"]
        }

        for cat, keywords in cat_keywords.items():
            if any(k in query_lower for k in keywords):
                category = cat
                break

        return max_price, category

    @classmethod
    def compare_products(cls, query: str, products: List[Product]) -> Optional[str]:
        """
        Fulfills product comparison requests such as 'Compare A vs B' or 'Which is better'.
        """
        query_lower = query.lower()
        matched: List[Product] = []

        # Find any catalog products mentioned in the query
        for p in products:
            if p.name.lower() in query_lower or (len(p.name) > 5 and p.name.lower()[:6] in query_lower):
                matched.append(p)

        if len(matched) < 2:
            return None

        # Take first two matching products for direct side-by-side comparison
        p1, p2 = matched[0], matched[1]
        
        stock_1 = "🟢 In Stock" if p1.stock > 0 else "🔴 Out of Stock"
        stock_2 = "🟢 In Stock" if p2.stock > 0 else "🔴 Out of Stock"

        # Determine the better choice based on pricing and stock
        better_choice = p1 if p1.price < p2.price and p1.stock > 0 else p2
        if p1.stock == 0 and p2.stock > 0:
            better_choice = p2
        elif p2.stock == 0 and p1.stock > 0:
            better_choice = p1

        comparison_text = (
            f"⚖️ **Intelligent Comparison: {p1.name} vs {p2.name}**\n\n"
            f"Here is a side-by-side spec comparison of both premium items:\n\n"
            f"| Specification | {p1.name} | {p2.name} |\n"
            f"| :--- | :--- | :--- |\n"
            f"| **Price** | ₹{p1.price:,.2f} | ₹{p2.price:,.2f} |\n"
            f"| **Category** | {p1.category} | {p2.category} |\n"
            f"| **Availability** | {stock_1} ({p1.stock} units) | {stock_2} ({p2.stock} units) |\n"
            f"| **Warranty** | {p1.warranty or '1-Year Limited'} | {p2.warranty or '1-Year Limited'} |\n"
            f"| **Return Policy** | {p1.return_policy or '30-Day Policy'} | {p2.return_policy or '30-Day Policy'} |\n\n"
            f"📝 **{p1.name} Description:** *{p1.description}*\n\n"
            f"📝 **{p2.name} Description:** *{p2.description}*\n\n"
            f"💡 **My Recommendation:**\n"
            f"I highly recommend **{better_choice.name}**! "
        )

        if better_choice.stock == 0:
            comparison_text += "Both products are temporarily out of stock, but you can request an instant email restock notification."
        elif better_choice == p1 and p1.price < p2.price:
            comparison_text += f"It offers better value for money at just **₹{p1.price:,.2f}** compared to ₹{p2.price:,.2f}."
        elif better_choice == p2 and p2.price < p1.price:
            comparison_text += f"It represents excellent value for money at just **₹{p2.price:,.2f}** compared to ₹{p1.price:,.2f}."
        else:
            comparison_text += f"It has great availability ({better_choice.stock} units in stock) and fits perfectly into your high-end setup!"

        return comparison_text

    @classmethod
    def get_upsell_suggestions(cls, primary_product: Product, all_products: List[Product]) -> List[Product]:
        """
        Suggests matching/complementary products based on the category of primary item.
        """
        suggestions = []
        # Accessories mapping
        target_category = "Accessories"
        if primary_product.category == "Smartphones":
            target_category = "Accessories"  # e.g., Power Bank
        elif primary_product.category == "Laptops":
            target_category = "Accessories"  # e.g., Keychron Keyboard
        elif primary_product.category == "Audio":
            target_category = "Accessories"

        # Find products in target category that are in stock
        for p in all_products:
            if p.category == target_category and p.id != primary_product.id and p.stock > 0:
                suggestions.append(p)
                if len(suggestions) >= 2:
                    break

        return suggestions

    @classmethod
    def answer_product_question(cls, query: str, session_context: Dict[str, Any]) -> str:
        """
        Searches the live database, processes recommendations, budgets, and matches.
        """
        products = cls.get_products_from_context(session_context)
        if not products:
            return "Our product database is currently updating. Please choose another support option below!"

        # 1. Handle Comparison Intent
        if "vs" in query.lower() or "compare" in query.lower() or "which is better" in query.lower() or "better option" in query.lower():
            comparison_res = cls.compare_products(query, products)
            if comparison_res:
                return comparison_res

        # 2. Parse natural language budget limits and category
        max_budget, category = cls.parse_budget_and_category(query)
        query_lower = query.lower()

        # 3. Filter products
        eligible_products = products
        if category:
            eligible_products = [p for p in eligible_products if p.category == category]
        
        if max_budget:
            eligible_products = [p for p in eligible_products if p.price <= max_budget]

        # Sort remaining products by price (or ratings/value for money)
        eligible_products.sort(key=lambda x: x.price)

        # If no items found within the specific budget, find items in the same category and explain
        if not eligible_products and max_budget:
            category_alternative_products = [p for p in products if p.category == category] if category else products
            category_alternative_products.sort(key=lambda x: x.price)
            
            if category_alternative_products:
                cheapest = category_alternative_products[0]
                reply = (
                    f"🔍 I searched our live database but couldn't find any {category or 'product'} under **₹{max_budget:,.2f}**.\n\n"
                    f"Our most affordable option in this section is:\n"
                    f"🛍️ **{cheapest.name}**\n"
                    f"• **Category:** {cheapest.category}\n"
                    f"• **Live Price:** **₹{cheapest.price:,.2f}**\n"
                    f"• **Stock Status:** {'🟢 In Stock' if cheapest.stock > 0 else '🔴 Out of Stock'}\n\n"
                    f"Would you like me to suggest products in a different budget range or browse our other premium collections?"
                )
                return reply

        # 4. If we have matches, let's recommend the best
        if eligible_products:
            primary = eligible_products[0]
            
            # Check stock status and find alternatives if out of stock
            stock_status = f"🟢 **In Stock** ({primary.stock} units remaining)" if primary.stock > 0 else "🔴 **Out Of Stock**"
            
            # Find alternatives if out of stock
            alternatives_str = ""
            if primary.stock == 0:
                alternatives = [p for p in eligible_products if p.id != primary.id and p.stock > 0][:2]
                if not alternatives:
                    alternatives = [p for p in products if p.category == primary.category and p.stock > 0][:2]
                
                if alternatives:
                    alternatives_str = "\n\n💡 **Recommended Alternative (In Stock):**\n"
                    for alt in alternatives:
                        alternatives_str += f"• **{alt.name}** (₹{alt.price:,.2f}) - 🟢 {alt.stock} left!\n"

            # Build reply
            reply = (
                f"🛍️ **Top Recommendation based on your request:**\n\n"
                f"🎯 **{primary.name}**\n"
                f"• **Live Price:** **₹{primary.price:,.2f}**\n"
                f"• **Category:** {primary.category}\n"
                f"• **Status:** {stock_status}\n"
                f"• **Warranty:** {primary.warranty or '1-Year Brand Warranty'}\n"
                f"• **Return Policy:** {primary.return_policy or '30-Day Hassle-Free Returns'}\n\n"
                f"📝 **Why I recommend it:**\n"
                f"• **Value for Money:** Unmatched performance-to-cost ratio in its category.\n"
                f"• **Specifications:** {primary.description}\n"
            )

            # Append alternatives if primary was out of stock
            if alternatives_str:
                reply += alternatives_str

            # Upsell / Cross-sell suggestions
            upsells = cls.get_upsell_suggestions(primary, products)
            if upsells and primary.stock > 0:
                reply += "\n\n🎁 **Complete Your Gear Setup (Recommended Add-ons):**\n"
                for upsell in upsells:
                    reply += f"• **{upsell.name}** (₹{upsell.price:,.2f}) - *Enhance your setup instantly!*\n"

            return reply

        # Default fallback if everything else fails
        return (
            "🛍️ **Oghaitong Premium AI Shop Assistant**\n\n"
            "I can help you browse, compare, and discover our premium gear catalog live!\n"
            "Try asking me things like:\n"
            "• *'Best headphones under ₹30,000'* \n"
            "• *'Recommend a keyboard'* \n"
            "• *'Compare iPhone 15 Pro Max vs Samsung Galaxy S24 Ultra'* \n"
            "• *'Suggest a smartwatch under 40000'* \n\n"
            "How can I help you level up your setup today?"
        )
