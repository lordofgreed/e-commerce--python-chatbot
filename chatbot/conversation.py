from typing import Dict, Any, List, Optional, Tuple
from chatbot.models import ChatSession
from chatbot.intents import Intents
from chatbot.services.order_service import OrderService
from chatbot.logger import logger

class ConversationManager:
    @staticmethod
    def extract_order_id(text: str) -> Optional[str]:
        """Attempt to extract an Order ID starting with 'OG' or standard UUID formats from user message."""
        text_clean = text.strip().upper()
        # Look for standard UUIDs or custom order IDs
        # Matches e.g. "OG-12345678" or UUID-like strings
        match = re_match = None
        import re
        
        # Check custom patterns
        uuid_pattern = re.compile(r'[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}', re.IGNORECASE)
        og_pattern = re.compile(r'\b(OG-[0-9a-zA-Z\-]+|OG[0-9a-zA-Z\-]+)\b', re.IGNORECASE)
        prod_pattern = re.compile(r'\b(prod-\d+|coup-\d+)\b', re.IGNORECASE)
        
        m_uuid = uuid_pattern.search(text)
        if m_uuid:
            return m_uuid.group(0)
            
        m_og = og_pattern.search(text)
        if m_og:
            return m_og.group(0)

        m_prod = prod_pattern.search(text)
        if m_prod:
            return m_prod.group(0)
            
        return None

    @classmethod
    def process_turn(
        cls, 
        message: str, 
        current_intent: str, 
        session_state: Dict[str, Any], 
        session_context: Dict[str, Any],
        history: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[str, Dict[str, Any], List[str]]:
        """
        Process a single chat turn. Resolves multi-turn flows (cancellation reasons, 
        order numbers) and handles session-persistent variables.
        """
        # Load or create active chat session memory
        session = ChatSession.from_dict(session_state)
        
        # Populate Customer Name if logged-in user exists in context
        user_profile = session_context.get("currentUser")
        if user_profile and isinstance(user_profile, dict):
            session.customer_name = user_profile.get("full_name") or user_profile.get("fullName")

        # Try to extract an order ID from the active input automatically
        extracted_order = cls.extract_order_id(message)
        if extracted_order:
            session.order_id = extracted_order
            logger.info(f"Extracted Order ID '{extracted_order}' from message '{message}'")

        # Define default quick replies
        default_quick_replies = [
            "📦 Track My Order",
            "❌ Cancel My Order",
            "↩ Return / Replace Item",
            "💰 Refund Status",
            "🚚 Shipping Information",
            "💳 Payment Issues",
            "📍 Update Delivery Address",
            "🛍 Product Information",
            "🎁 Offers & Coupons",
            "📞 Contact Support",
            "❓ FAQ"
        ]

        # -------------------------------------------------------------
        # 1. FLOW OVERRIDES: Check if we are continuation of an active flow
        # -------------------------------------------------------------
        
        # CASE A: TRACK_ORDER Continuation
        if session.recent_intent == Intents.TRACK_ORDER and current_intent == Intents.UNKNOWN:
            # If the user typed something that looks like search input, process it
            if OrderService.validate_tracking_input(message):
                order = OrderService.search_order(message, session_context)
                if order:
                    session.order_id = order.id
                    session.recent_intent = "UNKNOWN" # reset flow
                    reply = (
                        f"🎉 **I found your order, {session.customer_name or 'Champion'}!** Here are the live logistics details:\n\n"
                        f"• **Order ID:** `{order.id}`\n"
                        f"• **Current Status:** **{order.status.upper()}**\n"
                        f"• **Payment Status:** {order.payment_status}\n"
                        f"• **Courier Partner:** {order.courier_partner}\n"
                        f"• **Tracking Number:** `{order.tracking_number}`\n"
                        f"• **Live Location:** *{order.current_location}*\n"
                        f"• **Courier Estimated Arrival:** **3 business days**\n"
                        f"• **Delivery Address:** {order.shipping_address.get('address', 'On file')}, {order.shipping_address.get('city', '')}\n"
                        f"• **Total Amount Paid:** ₹{order.total_amount:,.2f}\n"
                    )
                    return reply, session.to_dict(), default_quick_replies
                else:
                    return (
                        f"🔍 **Order not found.**\n\n"
                        f"I scanned our live databases for **'{message}'** but couldn't locate any matching records.\n\n"
                        f"Could you please verify your Order ID (starts with 'OG') or email address and reply again? Or choose one below:",
                        session.to_dict(),
                        ["📦 Track My Order", "📞 Contact Support", "🏠 Main Menu"]
                    )

        # CASE B: CANCEL_ORDER Continuation (Awaiting Cancellation Reason)
        if session.recent_intent == Intents.CANCEL_ORDER:
            # Check if user selected or provided a cancellation reason
            reasons = ["changed mind", "wrong item", "found better price", "delivery delay", "other"]
            cleaned_msg = message.lower().strip()
            matched_reason = None
            for r in reasons:
                if r in cleaned_msg:
                    matched_reason = r.title()
                    break

            if matched_reason or len(message) > 4:
                reason_to_use = matched_reason or message
                order_id = session.order_id
                
                if not order_id:
                    # Let's see if we have orders in context to cancel
                    orders = OrderService.get_orders_from_context(session_context)
                    if orders:
                        # Pick most recent non-shipped order
                        eligible_orders = [o for o in orders if o.status in ["pending", "paid"]]
                        if eligible_orders:
                            order_id = eligible_orders[-1].id
                
                if order_id:
                    success, reply = OrderService.cancel_order(order_id, reason_to_use, session_context)
                    if success:
                        session.recent_intent = "UNKNOWN" # reset flow
                    return reply, session.to_dict(), default_quick_replies
                else:
                    session.selected_options["cancel_reason"] = reason_to_use
                    session.recent_intent = "CANCEL_ORDER_AWAITING_ID"
                    return (
                        f"Got it. Reason: *{reason_to_use}*.\n\n"
                        f"To complete the cancellation, please enter or click your **Order ID** below:",
                        session.to_dict(),
                        [o.id for o in OrderService.get_orders_from_context(session_context) if o.status in ["pending", "paid"]][:3] + ["📞 Contact Support"]
                    )

        # CASE C: CANCEL_ORDER Awaiting Order ID
        if session.recent_intent == "CANCEL_ORDER_AWAITING_ID":
            reason = session.selected_options.get("cancel_reason", "Changed Mind")
            success, reply = OrderService.cancel_order(message, reason, session_context)
            if success:
                session.recent_intent = "UNKNOWN"
            return reply, session.to_dict(), default_quick_replies

        # -------------------------------------------------------------
        # 1.5. GEMINI AI SHOPPING ASSISTANT INTEGRATION
        # -------------------------------------------------------------
        from chatbot.services.gemini_service import GeminiService
        if GeminiService.get_api_key():
            # Gather live products
            from chatbot.services.product_service import ProductService
            products_list = ProductService.get_products_from_context(session_context)
            
            # Format history for Gemini API
            gemini_contents = []
            if history:
                for h in history:
                    # Map bot role to model
                    role = "user" if h.get("role") == "user" else "model"
                    text = h.get("text", h.get("message", ""))
                    if text:
                        gemini_contents.append({
                            "role": role,
                            "parts": [{"text": text}]
                        })
            
            # Append the current user message
            gemini_contents.append({
                "role": "user",
                "parts": [{"text": message}]
            })
            
            # Build system instruction with live product catalog
            sys_instruction = GeminiService.build_system_instruction(products_list)
            
            # Request intelligent response from Gemini
            gemini_reply = GeminiService.call_gemini(gemini_contents, sys_instruction)
            if gemini_reply:
                # Update recent intent to match current if applicable
                if current_intent != Intents.UNKNOWN:
                    session.recent_intent = current_intent
                return gemini_reply, session.to_dict(), default_quick_replies

        # -------------------------------------------------------------
        # 2. INTENT HANDLER ROUTING
        # -------------------------------------------------------------
        
        # Save intent history
        if current_intent != Intents.UNKNOWN:
            session.recent_intent = current_intent

        if current_intent == Intents.GREETING:
            greeting_name = f" **{session.customer_name}**" if session.customer_name else ""
            reply = (
                f"Hello{greeting_name} 👋\n\n"
                f"I'm **Oghaitong**, your AI shopping assistant.\n\n"
                f"How can I help you today? ⚡"
            )
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.HELP_COMMAND or current_intent == Intents.FAQ:
            reply = (
                "👋 Welcome to **Oghaitong Premium Support**!\n\n"
                "I'm your intelligent virtual gaming-concierge assistant. Here is what you can ask me about:\n"
                "• 📦 **Track My Order** — *find out where your gear is*\n"
                "• 🛑 **Cancel My Order** — *cancellation policy & refund rules*\n"
                "• 🔄 **Return / Replace** — *our hassle-free 30-day policy*\n"
                "• 💰 **Refund Status** — *timelines and active transaction lookups*\n"
                "• 🎧 **Product Information** — *Aura headphones, specs & warranties*\n"
                "• 🚚 **Shipping Information** — *standard delivery, transit speeds, and costs*\n"
                "• 💳 **Payment Issues** — *handling Razorpay transactions and UPI declines*\n"
                "• 📞 **Contact Support** — *reach our human support desk instantly*\n\n"
                "Just type any keyword or select an action button below!"
            )
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.TRACK_ORDER:
            # If we already have an order ID in context, tracking it is super easy!
            if session.order_id:
                order = OrderService.search_order(session.order_id, session_context)
                if order:
                    return (
                        f"I found tracking details for your recent order **{order.id}**:\n\n"
                        f"• **Current Status:** **{order.status.upper()}**\n"
                        f"• **Courier Partner:** {order.courier_partner}\n"
                        f"• **Tracking Number:** `{order.tracking_number}`\n"
                        f"• **Current Location:** *{order.current_location}*\n\n"
                        f"Would you like to search for a different order, check shipping speeds, or view delivery times?",
                        session.to_dict(),
                        ["📦 Track My Order", "🚚 Shipping Status", "📅 Estimated Delivery", "📞 Contact Support"]
                    )

            # Prompt the track order options
            reply = (
                "I can certainly help you track your gear! 📦📍\n\n"
                "To get started, please select one of the specific lookup paths below:"
            )
            return reply, session.to_dict(), [
                "📦 Track My Order",
                "🚚 Shipping Status",
                "📅 Estimated Delivery",
                "📞 Contact Support"
            ]

        elif current_intent == Intents.CANCEL_ORDER:
            orders = OrderService.get_orders_from_context(session_context)
            cancellable = [o for o in orders if o.status in ["pending", "paid"]]
            
            if not cancellable:
                reply = (
                    "🛑 **Cancel My Order**\n\n"
                    "• **Timeframe:** Orders can be cancelled for a full refund within **2 hours** of placement (before dispatch).\n"
                    "• **Next Step:** Since I don't see any active un-shipped orders in your current session, "
                    "please provide your **Order ID** (starts with 'OG') to cancel, or select one of the common reasons below:"
                )
            else:
                reply = (
                    "🛑 **Cancel My Order**\n\n"
                    f"I see you have an active un-shipped order: **{cancellable[-1].id}**.\n\n"
                    "Please select or enter your cancellation reason below to proceed:"
                )
            return reply, session.to_dict(), [
                "Changed Mind",
                "Wrong Item",
                "Found Better Price",
                "Delivery Delay",
                "Other"
            ]

        elif current_intent == Intents.RETURN_REPLACE:
            reply = (
                "🔄 **Return / Replace Product**\n\n"
                "Your satisfaction is our absolute priority! We offer a hassle-free **30-Day Return & Exchange Window**.\n\n"
                "• **How it works:**\n"
                "  1. Items must be in pristine, unused condition with original packaging.\n"
                "  2. Email **support@oghaitong.com** with your Order ID and return reason.\n"
                "  3. We will instantly email you a pre-paid courier shipping label.\n\n"
                "• **Refund Timeline:** Once our hub inspects the returned item, a full refund is credited back inside 2 business days."
            )
            return reply, session.to_dict(), ["🔄 Return Product", "🔄 Replace Product", "💰 Refund Policy"]

        elif current_intent == Intents.REFUND_STATUS:
            from chatbot.services.refund_service import RefundService
            reply = RefundService.get_refund_status(session.order_id, session_context)
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.DELIVERY_ADDRESS:
            reply = (
                "📍 **Update Shipping Delivery Address**\n\n"
                "• **Eligibility:** You can change your shipping address anytime *before* your order status changes to **Shipped** (typically within 2 hours of purchase).\n"
                "• **How to Update:**\n"
                "  1. Send your **Order ID** and the new correct address to **support@oghaitong.com** immediately.\n"
                "  2. Or, open a priority ticket in your **User Dashboard** console.\n\n"
                "If your item has already shipped, we will contact the courier partner to attempt a delivery re-routing, but this is subject to feasibility."
            )
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.PAYMENT_ISSUES:
            from chatbot.services.payment_service import PaymentService
            reply = PaymentService.get_payment_info()
            return reply, session.to_dict(), ["💳 Payment Status", "💳 Retry Payment", "📞 Contact Support"]

        elif current_intent == Intents.PRODUCT_QUESTIONS:
            from chatbot.services.product_service import ProductService
            reply = ProductService.answer_product_question(message, session_context)
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.SHIPPING_QUESTIONS:
            from chatbot.services.shipping_service import ShippingService
            reply = ShippingService.get_shipping_info()
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.OFFERS_COUPONS:
            reply = (
                "🎁 **OGhaitong Active Offers & Promo Coupons**\n\n"
                "Level up your shopping experience with our premium discounts!\n\n"
                "• **Active Code:** **OGGAMER10** — *Get 10% OFF on all premium audio and gaming accessories! (Min purchase: ₹1,000)*\n"
                "• **First Order Promo:** Use code **WELCOME10** for 10% off your introductory purchase.\n"
                "• **Newsletter Boost:** Sign up for email campaigns in our footer to unlock a one-time 15% discount code.\n\n"
                "Just enter your coupon code in the Promo Code field during checkout to redeem!"
            )
            return reply, session.to_dict(), default_quick_replies

        elif current_intent == Intents.CONTACT_SUPPORT:
            from chatbot.services.customer_service import CustomerService
            reply = CustomerService.get_contact_support_info()
            return reply, session.to_dict(), default_quick_replies

        # -------------------------------------------------------------
        # 3. UNKNOWN / FALLBACK ROUTING
        # -------------------------------------------------------------
        
        # Check if they clicked or typed one of the menu labels
        if "track" in message.lower() or "shipping status" in message.lower() or "estimated delivery" in message.lower():
            # Treat as track order prompt
            session.recent_intent = Intents.TRACK_ORDER
            reply = (
                "📦 **Track My Order Lookup**\n\n"
                "Please enter one of the following details so I can search your package:\n"
                "• Your **Order ID** (e.g. *OG-12345678*)\n"
                "• Your **Registered Email Address**\n"
                "• Your **Registered Phone Number**"
            )
            return reply, session.to_dict(), ["📞 Contact Support", "🏠 Main Menu"]

        # Fallback to the advanced Python recommendation/support helper
        from chatbot.services.product_service import ProductService
        reply = ProductService.answer_product_question(message, session_context)
        return reply, session.to_dict(), default_quick_replies
