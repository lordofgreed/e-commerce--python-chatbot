from typing import Dict, Any, Tuple, Optional
from chatbot.models import Order
from chatbot.services.order_service import OrderService

class RefundService:
    @classmethod
    def get_refund_status(cls, search_query: Optional[str], session_context: Dict[str, Any]) -> str:
        """
        Check and output refund status for a cancelled or returned order.
        """
        if not search_query:
            return (
                "💰 **Refund Status Center**\n\n"
                "We process refunds instantly upon order cancellation or returned item verification.\n\n"
                "• **Payment Method:** Refunds are credited back to your original payment mode (UPI, Card, Net Banking) via Razorpay, or to your bank account if COD was used.\n"
                "• **Processing Timeline:**\n"
                "  - UPI & Wallets: **24-48 Hours**\n"
                "  - Cards & Netbanking: **2-3 Business Days**\n"
                "  - COD Bank transfers: **3-5 Business Days**\n\n"
                "To look up a *specific* refund, please type or enter your **Order ID**."
            )

        # Look up the order to see its live state
        order = OrderService.search_order(search_query, session_context)
        if not order:
            return (
                f"I couldn't find an order with ID or tracking info matching **{search_query}**.\n\n"
                "To check a generic refund status, please verify your Order ID and try again, or write to **support@oghaitong.com**."
            )

        if order.status != "cancelled":
            return (
                f"🔍 **Order Look-up:** Order **{order.id}** is currently in **'{order.status.upper()}'** status.\n\n"
                "Since this order is not cancelled or returned, there is no active refund in progress. "
                "If you need to cancel this order, please select the **Cancel My Order** option from the homepage!"
            )

        # Order is cancelled
        refund_ref = f"PAY-REF-{abs(hash(order.id)) % 10000000:07d}"
        return (
            f"💰 **Active Refund Details**\n\n"
            f"• **Order ID:** {order.id}\n"
            f"• **Refund Status:** **Processing / Transferred**\n"
            f"• **Refund Value:** **₹{order.total_amount:,.2f}**\n"
            f"• **Refund Method:** Original payment gateway ({order.payment_method.upper()})\n"
            f"• **Reference Number:** {refund_ref}\n"
            f"• **Estimated Completion:** Inside 2 business days.\n\n"
            f"If you do not see the credit in your account within 3 business days, please share the Reference Number above with your bank support."
        )
