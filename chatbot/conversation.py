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
        # 1. GUIDED INTERACTIVE STATEFUL WORKFLOWS
        # -------------------------------------------------------------

        # Define active workflow states
        ACTIVE_WORKFLOW_STATES = {
            "TRACK_ORDER_AWAITING_ID",
            "CANCEL_ORDER_AWAITING_ID",
            "CANCEL_ORDER_CONFIRMATION",
            "RETURN_AWAITING_ID",
            "RETURN_AWAITING_ACTION",
            "RETURN_AWAITING_REASON",
            "RETURN_AWAITING_IMAGES",
            "REFUND_AWAITING_ID",
            "WARRANTY_AWAITING_ID",
            "SUPPORT_AWAITING_METHOD",
            "SUPPORT_LIVE_CHAT_AWAITING_ISSUE",
            "SUPPORT_EMAIL_AWAITING_ISSUE"
        }

        # GLOBAL RESET OVERRIDE
        cleaned_msg = message.strip().lower()
        if session.recent_intent in ACTIVE_WORKFLOW_STATES and cleaned_msg in ["cancel", "exit", "stop"]:
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            return (
                "Workflow cancelled. What else can I help you with today? ⚡",
                session.to_dict(),
                default_quick_replies
            )

        # 1.1 ACTIVE GUIDED WORKFLOWS STATE CONTINUATIONS

        # TRACK_ORDER CONTINUATION
        if session.recent_intent == "TRACK_ORDER_AWAITING_ID":
            val = message.strip()
            if not val or len(val) < 4:
                return (
                    "Please enter a valid Shipment ID or Order ID (at least 4 characters). You can also type **Cancel** to exit.",
                    session.to_dict(),
                    ["Cancel"]
                )
            from chatbot.services.placeholder_services import track_order
            res_data = track_order(val)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                f"Thank you! Your Shipment ID has been received. Order tracking will become available once the shipment database is connected.\n\n"
                f"ℹ️ **Shipment Details:**\n"
                f"• **Order ID:** `{res_data['order_id']}`\n"
                f"• **Status:** {res_data['status']}\n"
                f"• **Courier:** {res_data['courier']}\n"
                f"• **Location:** {res_data['current_location']}\n"
                f"• **Est. Delivery:** {res_data['estimated_delivery']}"
            )
            return reply, session.to_dict(), default_quick_replies

        # CANCEL_ORDER CONTINUATIONS
        if session.recent_intent == "CANCEL_ORDER_AWAITING_ID":
            val = message.strip()
            if not val or len(val) < 4:
                return (
                    "Please enter a valid Order ID (at least 4 characters). You can also type **Cancel** to exit.",
                    session.to_dict(),
                    ["Cancel"]
                )
            session.selected_options["cancel_order_id"] = val
            session.recent_intent = "CANCEL_ORDER_CONFIRMATION"
            return (
                f"Are you sure you want to cancel this order ({val})?",
                session.to_dict(),
                ["YES", "NO"]
            )

        if session.recent_intent == "CANCEL_ORDER_CONFIRMATION":
            choice = message.strip().upper()
            if choice == "YES":
                from chatbot.services.placeholder_services import cancel_order
                order_id = session.selected_options.get("cancel_order_id", "Unknown")
                res_data = cancel_order(order_id)
                session.recent_intent = "UNKNOWN"
                session.selected_options = {}
                reply = (
                    "Your cancellation request has been received successfully.\n\n"
                    f"ℹ️ **Status:** Order `{order_id}` cancellation request recorded."
                )
                return reply, session.to_dict(), default_quick_replies
            elif choice == "NO":
                session.recent_intent = "UNKNOWN"
                session.selected_options = {}
                return (
                    "Cancellation cancelled. Your order remains active! ⚡",
                    session.to_dict(),
                    default_quick_replies
                )
            else:
                return (
                    "Please confirm with **YES** or **NO**. Are you sure you want to cancel this order?",
                    session.to_dict(),
                    ["YES", "NO"]
                )

        # RETURN_REPLACE CONTINUATIONS
        if session.recent_intent == "RETURN_AWAITING_ID":
            val = message.strip()
            if not val or len(val) < 4:
                return (
                    "Please enter a valid Order ID (at least 4 characters). You can also type **Cancel** to exit.",
                    session.to_dict(),
                    ["Cancel"]
                )
            session.selected_options["return_order_id"] = val
            session.recent_intent = "RETURN_AWAITING_ACTION"
            return (
                "Would you like to Return or Replace the item?",
                session.to_dict(),
                ["Return", "Replace"]
            )

        if session.recent_intent == "RETURN_AWAITING_ACTION":
            choice = message.strip().capitalize()
            if choice not in ["Return", "Replace"]:
                return (
                    "Please choose either **Return** or **Replace**:",
                    session.to_dict(),
                    ["Return", "Replace"]
                )
            session.selected_options["return_action"] = choice
            session.recent_intent = "RETURN_AWAITING_REASON"
            return (
                "Please tell us the reason.",
                session.to_dict(),
                ["Incorrect Item", "Defective/Damaged", "Performance Issues", "Changed Mind"]
            )

        if session.recent_intent == "RETURN_AWAITING_REASON":
            reason = message.strip()
            if not reason:
                return (
                    "Please tell us the reason.",
                    session.to_dict(),
                    ["Incorrect Item", "Defective/Damaged", "Performance Issues", "Changed Mind"]
                )
            session.selected_options["return_reason"] = reason
            session.recent_intent = "RETURN_AWAITING_IMAGES"
            return (
                "(Optional) Please upload product images if any, or click **Skip** to submit.",
                session.to_dict(),
                ["Skip"]
            )

        if session.recent_intent == "RETURN_AWAITING_IMAGES":
            images_input = message.strip()
            images = []
            if images_input.lower() != "skip" and images_input:
                images.append(images_input)
            from chatbot.services.placeholder_services import create_return_request
            order_id = session.selected_options.get("return_order_id", "Unknown")
            action = session.selected_options.get("return_action", "Return")
            reason = session.selected_options.get("return_reason", "")
            res_data = create_return_request(order_id, action, reason, images)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                "Your request has been submitted successfully.\n\n"
                f"ℹ️ **Submission Details:**\n"
                f"• **Order ID:** `{order_id}`\n"
                f"• **Action:** {action}\n"
                f"• **Reason:** {reason}"
            )
            return reply, session.to_dict(), default_quick_replies

        # REFUND CONTINUATION
        if session.recent_intent == "REFUND_AWAITING_ID":
            val = message.strip()
            if not val or len(val) < 4:
                return (
                    "Please enter a valid Refund ID or Order ID (at least 4 characters). You can also type **Cancel** to exit.",
                    session.to_dict(),
                    ["Cancel"]
                )
            from chatbot.services.placeholder_services import check_refund
            res_data = check_refund(val)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                "Refund lookup will be available after payment database integration.\n\n"
                f"ℹ️ **Refund Status Details:**\n"
                f"• **Refund ID / Order ID:** `{val}`\n"
                f"• **Status:** {res_data['status']}\n"
                f"• **Refund Amount:** {res_data['refund_amount']}\n"
                f"• **Refund Method:** {res_data['refund_method']}\n"
                f"• **Expected Completion:** {res_data['expected_date']}"
            )
            return reply, session.to_dict(), default_quick_replies

        # WARRANTY CONTINUATION
        if session.recent_intent == "WARRANTY_AWAITING_ID":
            val = message.strip()
            if not val or len(val) < 4:
                return (
                    "Please enter a valid Product Serial Number or Order ID (at least 4 characters). You can also type **Cancel** to exit.",
                    session.to_dict(),
                    ["Cancel"]
                )
            from chatbot.services.placeholder_services import check_warranty
            res_data = check_warranty(val)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                "Warranty lookup will become available after the product database is connected.\n\n"
                f"ℹ️ **Warranty Details:**\n"
                f"• **Serial/Order ID:** `{val}`\n"
                f"• **Warranty Status:** {res_data['status']}\n"
                f"• **Expiry Date:** {res_data['expiry_date']}\n"
                f"• **Coverage:** {res_data['coverage']}"
            )
            return reply, session.to_dict(), default_quick_replies

        # SUPPORT CONTINUATIONS
        if session.recent_intent == "SUPPORT_AWAITING_METHOD":
            choice = message.strip().lower()
            if "live" in choice or "chat" in choice:
                session.recent_intent = "SUPPORT_LIVE_CHAT_AWAITING_ISSUE"
                return (
                    "Please describe the issue you are experiencing.",
                    session.to_dict(),
                    ["Cancel"]
                )
            elif "email" in choice or "ticket" in choice:
                session.recent_intent = "SUPPORT_EMAIL_AWAITING_ISSUE"
                return (
                    "Please describe the issue for your email ticket.",
                    session.to_dict(),
                    ["Cancel"]
                )
            elif "phone" in choice or "call" in choice:
                session.recent_intent = "UNKNOWN"
                session.selected_options = {}
                reply = (
                    "Our customer support squad is standing by!\n\n"
                    "📞 **Phone Support:**\n"
                    "• **Number:** +91 98765 43210\n"
                    "• **Business Hours:** Mon - Sat, 9:00 AM to 6:00 PM IST"
                )
                return reply, session.to_dict(), default_quick_replies
            else:
                return (
                    "Please select one of the contact options below:",
                    session.to_dict(),
                    ["Live Chat", "Email Support", "Phone Support"]
                )

        if session.recent_intent == "SUPPORT_LIVE_CHAT_AWAITING_ISSUE":
            val = message.strip()
            if not val:
                return (
                    "Please describe your issue so we can connect you to the right agent:",
                    session.to_dict(),
                    ["Cancel"]
                )
            from chatbot.services.placeholder_services import create_live_chat
            res_data = create_live_chat(val)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                "Connecting to a live agent...\n\n"
                f"ℹ️ **Chat Request Status:** {res_data['message']}\n"
                f"• **Session ID:** `{res_data['chat_session_id']}`\n"
                f"• **Subject:** {val}"
            )
            return reply, session.to_dict(), default_quick_replies

        if session.recent_intent == "SUPPORT_EMAIL_AWAITING_ISSUE":
            val = message.strip()
            if not val:
                return (
                    "Please describe your issue to submit a support ticket:",
                    session.to_dict(),
                    ["Cancel"]
                )
            from chatbot.services.placeholder_services import create_support_ticket
            res_data = create_support_ticket(val)
            session.recent_intent = "UNKNOWN"
            session.selected_options = {}
            reply = (
                "Your support ticket has been created successfully. We'll reach out to you within 12-24 hours.\n\n"
                f"ℹ️ **Ticket Details:**\n"
                f"• **Ticket ID:** `{res_data['ticket_id']}`\n"
                f"• **Subject:** {val}"
            )
            return reply, session.to_dict(), default_quick_replies


        # 1.2 WORKFLOW INITIATION ROUTERS
        # Catch and initiate interactive stateful workflows when matched from direct intents or button text

        # A. Track My Order
        if current_intent == Intents.TRACK_ORDER:
            session.recent_intent = "TRACK_ORDER_AWAITING_ID"
            session.selected_options = {}
            return (
                "Please enter your Shipment ID or Order ID.",
                session.to_dict(),
                ["Cancel"]
            )
            
        # B. Cancel My Order
        if current_intent == Intents.CANCEL_ORDER:
            session.recent_intent = "CANCEL_ORDER_AWAITING_ID"
            session.selected_options = {}
            return (
                "Please enter your Order ID.",
                session.to_dict(),
                ["Cancel"]
            )
            
        # C. Return / Replace Item
        if current_intent == Intents.RETURN_REPLACE:
            session.recent_intent = "RETURN_AWAITING_ID"
            session.selected_options = {}
            return (
                "Please enter your Order ID.",
                session.to_dict(),
                ["Cancel"]
            )
            
        # D. Refund Status
        if current_intent == Intents.REFUND_STATUS:
            session.recent_intent = "REFUND_AWAITING_ID"
            session.selected_options = {}
            return (
                "Please enter your Refund ID or Order ID.",
                session.to_dict(),
                ["Cancel"]
            )
            
        # E. Warranty Information
        if "warranty" in cleaned_msg or current_intent == "WARRANTY_INFO":
            session.recent_intent = "WARRANTY_AWAITING_ID"
            session.selected_options = {}
            return (
                "Please enter your Product Serial Number or Order ID.",
                session.to_dict(),
                ["Cancel"]
            )
            
        # F. Contact Support
        if current_intent == Intents.CONTACT_SUPPORT:
            session.recent_intent = "SUPPORT_AWAITING_METHOD"
            session.selected_options = {}
            return (
                "How would you like to contact us?",
                session.to_dict(),
                ["Live Chat", "Email Support", "Phone Support"]
            )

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
