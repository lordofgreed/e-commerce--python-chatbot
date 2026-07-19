from typing import Dict, Any

class PaymentService:
    @staticmethod
    def get_payment_info() -> str:
        return (
            "💳 **OGhaitong Secure Payments Support**\n\n"
            "All checkout payments are routed via **Razorpay**, India's leading secure payment gateway, backed by 256-bit SSL encryption.\n\n"
            "• **Accepted Payment Modes:**\n"
            "  - **UPI** (Google Pay, PhonePe, Paytm, BHIM)\n"
            "  - **Cards** (Visa, MasterCard, RuPay, Maestro credit/debit cards)\n"
            "  - **Netbanking** (All major Indian banks)\n"
            "  - **Cash on Delivery (COD)** (Available for orders under ₹10,000)\n\n"
            "⚠️ **Money Deducted But Order Failed?**\n"
            "If your bank account was debited but you didn't receive an order confirmation, don't worry! This is a standard 'payment gateway handoff delay'.\n"
            "1. Razorpay's auto-reconciler checks these hourly.\n"
            "2. If the payment failed, the amount is **automatically refunded** to your source account in **2-3 business days**.\n"
            "3. If the payment succeeded, your order status will automatically shift to **Paid** within an hour.\n\n"
            "For active concerns, feel free to share your payment transaction ID with support@oghaitong.com."
        )
