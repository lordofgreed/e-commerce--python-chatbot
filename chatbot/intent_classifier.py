import re
from chatbot.intents import Intents
from chatbot.logger import logger

class IntentClassifier:
    def __init__(self):
        # Precise exact and substring matching phrases
        self.intent_keywords = {
            Intents.TRACK_ORDER: [
                "where is my order", "track my order", "my parcel", "delivery status", 
                "has my order shipped", "order tracking", "where's my package", 
                "order location", "track package", "when will my order arrive",
                "track", "where is my package", "order status", "delivery update"
            ],
            Intents.CANCEL_ORDER: [
                "cancel my order", "stop my order", "don't deliver", "ordered by mistake", 
                "i changed my mind", "wrong product", "cancel", "stop order", "cancellation"
            ],
            Intents.RETURN_REPLACE: [
                "return item", "replace item", "damaged item", "exchange product", 
                "wrong product received", "return", "replace", "exchange", "refund item"
            ],
            Intents.REFUND_STATUS: [
                "refund", "money back", "refund update", "refund status", 
                "when will i get my money", "refund speed", "get refund"
            ],
            Intents.DELIVERY_ADDRESS: [
                "update address", "wrong address", "change address", "deliver elsewhere",
                "modify address", "shipping address change", "wrong shipping address"
            ],
            Intents.PAYMENT_ISSUES: [
                "payment failed", "money deducted", "upi failed", "card failed", "cod",
                "payment failure", "razorpay failed", "failed payment", "transaction fail"
            ],
            Intents.PRODUCT_QUESTIONS: [
                "availability", "stock", "specifications", "color", "size", "warranty", 
                "guarantee", "features", "specs", "materials", "out of stock", "restock"
            ],
            Intents.SHIPPING_QUESTIONS: [
                "shipping cost", "express delivery", "same-day delivery", "delivery time", 
                "shipping policy", "shipping speed", "shipping fee", "delivery charge",
                "how long does shipping take"
            ],
            Intents.OFFERS_COUPONS: [
                "discount", "coupon", "promo code", "cashback", "offers", "promotions",
                "discount code", "deal", "deals", "save money"
            ],
            Intents.FAQ: [
                "faq", "frequently asked questions", "frequently asked", "qna", 
                "common questions", "general questions"
            ],
            Intents.CONTACT_SUPPORT: [
                "contact", "human", "support", "email", "phone", "agent", "person", 
                "representative", "call", "help me talk to a human", "customer service"
            ],
            Intents.GREETING: [
                "hello", "hi", "hey", "greetings", "yo", "good morning", "good afternoon"
            ],
            Intents.HELP_COMMAND: [
                "help", "menu", "options", "commands", "what can you do", "info"
            ]
        }

    def classify(self, text: str) -> str:
        if not text:
            return Intents.UNKNOWN
        
        normalized = text.lower().strip()
        # Remove common punctuation for clean parsing
        cleaned = re.sub(r'[^\w\s\?\-]', '', normalized)

        # Check for exact matches and strong substring triggers
        for intent, phrases in self.intent_keywords.items():
            for phrase in phrases:
                # Direct match or containment of phrases as full phrases/word boundaries
                if phrase in cleaned or phrase in normalized:
                    logger.info(f"Matched intent '{intent}' using phrase '{phrase}' for text: '{text}'")
                    return intent

        # Secondary word-token based score mapping if no direct phrase matched
        scores = {intent: 0 for intent in self.intent_keywords.keys()}
        tokens = cleaned.split()
        
        for token in tokens:
            if len(token) < 3: # Skip short noise words
                continue
            for intent, phrases in self.intent_keywords.items():
                for phrase in phrases:
                    if token in phrase:
                        scores[intent] += 1

        best_intent = max(scores, key=scores.get)
        if scores[best_intent] > 0:
            logger.info(f"Token-scored intent '{best_intent}' with score {scores[best_intent]} for text: '{text}'")
            return best_intent

        logger.info(f"Unable to classify intent for text: '{text}'. Defaulting to UNKNOWN.")
        return Intents.UNKNOWN
