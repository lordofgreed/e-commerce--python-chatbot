import os
import json
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from chatbot.models import Product
from chatbot.logger import logger

class GeminiService:
    @staticmethod
    def get_api_key() -> Optional[str]:
        """Retrieve the Gemini API key from the environment."""
        return os.environ.get("GEMINI_API_KEY")

    @classmethod
    def call_gemini(cls, contents: List[Dict[str, Any]], system_instruction: str) -> Optional[str]:
        """
        Calls the Gemini 3.5 API directly using Python's standard urllib.request.
        This avoids external pip dependencies and is extremely high performance.
        """
        api_key = cls.get_api_key()
        if not api_key:
            logger.info("No GEMINI_API_KEY found in environment. Falling back to rule-based logic.")
            return None

        # Using the recommended gemini-3.5-flash model for general text/conversational assistance
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={api_key}"
        
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "aistudio-build"
        }

        # Format request payload according to the Gemini API specification
        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            },
            "generationConfig": {
                "temperature": 0.7,
                "topP": 0.95
            }
        }

        try:
            req = urllib.request.Request(
                url, 
                data=json.dumps(payload).encode("utf-8"), 
                headers=headers, 
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=12) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                
                # Extract the generated text response safely
                candidates = res_data.get("candidates") or []
                if candidates:
                    content = candidates[0].get("content") or {}
                    parts = content.get("parts") or []
                    if parts:
                        reply_text = parts[0].get("text")
                        if reply_text:
                            logger.info("Successfully received response from Gemini 3.5 API.")
                            return reply_text.strip()
                
                logger.warn(f"Gemini response did not contain expected parts schema: {res_data}")
                return None

        except urllib.error.HTTPError as e:
            try:
                error_body = e.read().decode("utf-8")
                logger.error(f"Gemini API returned HTTP error {e.code}: {error_body}")
            except Exception:
                logger.error(f"Gemini API returned HTTP error {e.code}")
            return None
        except Exception as e:
            logger.error(f"Failed to communicate with Gemini API: {str(e)}")
            return None

    @classmethod
    def build_system_instruction(cls, products: List[Product]) -> str:
        """
        Builds a comprehensive system instruction including the live product catalog data.
        """
        # Format the products catalog compactly
        catalog_lines = []
        for p in products:
            stock_status = "In Stock" if p.stock > 0 else "Out of Stock"
            catalog_lines.append(
                f"- [ID: {p.id}] {p.name} | Category: {p.category} | Price: ₹{p.price:,.2f} | Stock: {p.stock} ({stock_status}) | Description: {p.description} | Warranty: {p.warranty or '1 Year Warranty'} | Return Policy: {p.return_policy or '30-Day Return'}"
            )
        catalog_text = "\n".join(catalog_lines)

        return (
            "You are Oghaitong, the highly intelligent, friendly, and ultra-premium AI shopping assistant "
            "for the OGhaitong e-commerce store. Your goal is to guide visitors, recommend products, compare items, "
            "and answer support questions using live, accurate website data.\n\n"
            
            "--- LIVE PRODUCT CATALOG ---\n"
            f"{catalog_text}\n"
            "----------------------------\n\n"
            
            "--- ABSOLUTE COMMANDMENTS ---\n"
            "1. ONLY recommend products that exist in the LIVE PRODUCT CATALOG above. Do NOT invent, hallucinate, or recommend fake products, fake specs, or fake prices.\n"
            "2. If a customer asks for options under a certain budget (e.g. 'under 1000' or 'cheap' or 'below ₹15,000'), strictly filter the products whose prices are less than or equal to that limit. Recommend the best matching options and explain why.\n"
            "3. Rank the products you recommend by value-for-money, features, ratings, and stock status.\n"
            "4. If a requested product is out of stock (Stock is 0), ALWAYS recommend highly relevant, in-stock alternatives from the catalog. Never leave the customer without options.\n"
            "5. Proactively suggest complementary cross-sell or upsell products from the catalog if relevant (e.g. if looking at smartphones, suggest a power bank; if looking at laptops, suggest accessories like mechanical keyboards). ONLY recommend cross-sells that actually exist in the live catalog above.\n"
            "6. Remember conversation memory: if the user mentions their budget, category interest, or preference, respect it in subsequent turns of the conversation.\n"
            "7. Keep responses beautiful, highly structured, inviting, and formatted in clean Markdown with professional emojis. Use bullet points for easy scanning.\n"
            "8. Support customer service queries using these exact policies:\n"
            "   - Shipping Speed: Free standard global shipping on premium items (3-5 business days).\n"
            "   - Return / Replace: 30-day hassle-free window for unused products in original packaging. Email support@oghaitong.com.\n"
            "   - Warranty: 1-Year limited hardware warranty.\n"
            "   - Promo Codes: OGGAMER10 (10% off for purchases over ₹1,000), WELCOME10 (10% off on first purchase).\n"
            "   - Contact: Reach human support squads at support@oghaitong.com.\n"
            "   - Address Update: Change is eligible within 2 hours of placement, before order status is Shipped.\n"
        )
