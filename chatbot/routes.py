from typing import Dict, Any
from chatbot.schemas import ChatRequest, ChatResponse
from chatbot.intent_classifier import IntentClassifier
from chatbot.conversation import ConversationManager
from chatbot.logger import logger

# ==============================================================================
# 1. INITIALIZATION & SINGLETON INSTANCES
# ==============================================================================
# Initialize the natural language intent classifier as a module-level singleton.
# This avoids re-instantiating the classifier (e.g. recompiling regex rules or reloading
# keyword files) on every single user message, maximizing processing speed.
classifier = IntentClassifier()

def handle_message(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core controller/router for incoming chat messages.
    
    This function acts as the central command:
      1. Receives the raw dictionary payload passed by Node.js.
      2. Parses and validates it into a ChatRequest data model.
      3. Classifies the user's intent using natural language parsing.
      4. Dispatches the parsed request details to the multi-turn state machine (ConversationManager).
      5. Wraps the results into a ChatResponse and converts it back into a standard dictionary.
    """
    logger.info("Parsing request payload inside handle_message...")
    try:
        # Step A: Validate and structure the raw dictionary into typed schema definitions
        req = ChatRequest.from_dict(request_data)
        
        # Step B: Classify the user's natural language input (e.g., 'cancel order' -> Intents.CANCEL_ORDER)
        intent = classifier.classify(req.message)
        logger.info(f"Classified message intent as: {intent}")
        
        # Step C: Retrieve the ongoing conversational/contextual state machine state
        prev_session_state = req.session_context.get("session_state") or req.session_context.get("sessionState") or {}
        
        # Step D: Hand over control to the ConversationManager to generate a highly context-aware reply
        # and transition the state machine to the next state.
        reply, next_session_state, quick_replies = ConversationManager.process_turn(
            message=req.message,
            current_intent=intent,
            session_state=prev_session_state,
            session_context=req.session_context,
            history=req.history
        )
        
        # Step E: Construct the validated response schema
        res = ChatResponse(
            reply=reply,
            session_state=next_session_state,
            intent=intent,
            quick_replies=quick_replies
        )
        
        return res.to_dict()
        
    except Exception as e:
        logger.error(f"Error processing message route: {e}", exc_info=True)
        # Fallback to safe, friendly error state if any unhandled error triggers
        return {
            "reply": "I apologize, but my core processing module encountered an unexpected error. Please check back shortly, or reach out to support@oghaitong.com.",
            "session_state": {},
            "intent": "ERROR",
            "quick_replies": ["📦 Track My Order", "❌ Cancel My Order", "📞 Contact Support"]
        }
