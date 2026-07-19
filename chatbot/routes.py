from typing import Dict, Any
from chatbot.schemas import ChatRequest, ChatResponse
from chatbot.intent_classifier import IntentClassifier
from chatbot.conversation import ConversationManager
from chatbot.logger import logger

# Singleton instances for performance
classifier = IntentClassifier()

def handle_message(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main entry point for chatbot logic. Takes request dictionary and routes
    to proper intent classifiers and services, returning the structured reply.
    """
    logger.info("Parsing request payload inside handle_message...")
    try:
        req = ChatRequest.from_dict(request_data)
        
        # Classify user's natural language input
        intent = classifier.classify(req.message)
        
        # Retrieve previous session state or default
        prev_session_state = req.session_context.get("session_state") or req.session_context.get("sessionState") or {}
        
        # Process the turn through conversation manager state machine
        reply, next_session_state, quick_replies = ConversationManager.process_turn(
            message=req.message,
            current_intent=intent,
            session_state=prev_session_state,
            session_context=req.session_context,
            history=req.history
        )
        
        # Create response payload
        res = ChatResponse(
            reply=reply,
            session_state=next_session_state,
            intent=intent,
            quick_replies=quick_replies
        )
        
        return res.to_dict()
        
    except Exception as e:
        logger.error(f"Error processing message route: {e}", exc_info=True)
        return {
            "reply": "I apologize, but my core processing module encountered an unexpected error. Please check back shortly, or reach out to support@oghaitong.com.",
            "session_state": {},
            "intent": "ERROR",
            "quick_replies": ["📦 Track My Order", "❌ Cancel My Order", "📞 Contact Support"]
        }
