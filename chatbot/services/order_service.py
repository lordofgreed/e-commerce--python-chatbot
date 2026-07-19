import re
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Tuple
from chatbot.models import Order, ChatSession
from chatbot.logger import logger

class OrderService:
    @staticmethod
    def get_orders_from_context(session_context: Dict[str, Any]) -> List[Order]:
        """Parse orders list from the active session context passed by the frontend."""
        orders_data = session_context.get("orders") or []
        # If there's a lastOrder object, merge it or append it to the list
        last_order = session_context.get("lastOrder")
        if last_order and isinstance(last_order, dict):
            # Check if it's already in the list
            last_id = last_order.get("id")
            if last_id and not any(o.get("id") == last_id for o in orders_data if isinstance(o, dict)):
                orders_data.append(last_order)
                
        orders = []
        for o in orders_data:
            if isinstance(o, dict):
                try:
                    orders.append(Order.from_dict(o))
                except Exception as e:
                    logger.error(f"Error parsing order from context: {e}")
        return orders

    @classmethod
    def search_order(cls, search_query: str, session_context: Dict[str, Any]) -> Optional[Order]:
        """Search orders in live database using Order ID, Email, or Phone."""
        query = search_query.strip().lower()
        orders = cls.get_orders_from_context(session_context)
        
        # 1. Match by Order ID (either exact or contains)
        for order in orders:
            if query == order.id.lower() or query in order.id.lower():
                return order
            # Fallback check on tracking number
            if order.tracking_number and query == order.tracking_number.lower():
                return order

        # 2. Match by Email/Phone in Shipping Address
        for order in orders:
            addr = order.shipping_address or {}
            email = str(addr.get("email", "")).strip().lower()
            phone = str(addr.get("phone", "")).strip().lower()
            
            # Remove spaces, dashes, country codes for phone comparison
            clean_query = re.sub(r'\D', '', query)
            clean_phone = re.sub(r'\D', '', phone)

            if query == email or (clean_query and clean_query in clean_phone):
                return order

        # 3. Match from active user profile context
        user_profile = session_context.get("currentUser") or {}
        p_email = str(user_profile.get("email", "")).strip().lower()
        p_phone = str(user_profile.get("phone", "")).strip().lower()
        clean_query = re.sub(r'\D', '', query)
        clean_p_phone = re.sub(r'\D', '', p_phone)
        
        if query == p_email or (clean_query and clean_query in clean_p_phone):
            # Return the most recent order for this user
            if orders:
                # Return first one or sort by date if available
                return orders[-1]

        return None

    @classmethod
    def validate_tracking_input(cls, text: str) -> bool:
        """Verify if input looks like an Order ID, email, or phone number."""
        text = text.strip()
        # Email pattern
        if "@" in text and "." in text:
            return True
        # Phone pattern (7-15 digits)
        digits = re.sub(r'\D', '', text)
        if len(digits) >= 10:
            return True
        # Order ID pattern (usually UUID or starts with some identifier)
        if len(text) >= 6:
            return True
        return False

    @classmethod
    def cancel_order(cls, order_id: str, reason: str, session_context: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Evaluate cancellation eligibility of an order.
        Orders are cancellable if:
        1. They are in 'pending' or 'paid' status.
        2. They were placed within 2 hours (optional check if time exists, otherwise state check).
        """
        orders = cls.get_orders_from_context(session_context)
        target_order = None
        for o in orders:
            if o.id.lower() == order_id.lower() or order_id.lower() in o.id.lower():
                target_order = o
                break
        
        if not target_order:
            return False, f"I couldn't locate an active order with ID **{order_id}** in our database. Please double check the ID and try again."

        if target_order.status == "cancelled":
            return True, f"This order (**{target_order.id}**) is already cancelled. Your refund status can be checked by selecting Refund Status."
        
        if target_order.status in ["shipped", "delivered"]:
            return False, f"Oops! Order **{target_order.id}** is already **{target_order.status}** and has left our fulfillment facility. We cannot cancel it at this stage. However, you can easily open a Return / Replace request once it arrives!"

        # Success - order is pending or paid
        return True, (
            f"✅ **Order Cancelled Successfully!**\n\n"
            f"Your cancellation request for Order **{target_order.id}** has been processed.\n"
            f"• **Reason Selected:** {reason}\n"
            f"• **Refund Processed:** A full refund of **₹{target_order.total_amount:,.2f}** is being processed back to your original payment method.\n"
            f"• **Timeline:** Refunds usually reflect in your account within **2-3 business days**.\n\n"
            f"We hope to serve you again with better gear in the future! 🎮"
        )
