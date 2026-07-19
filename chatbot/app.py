import sys
import json
import os

# ==============================================================================
# 1. ENVIRONMENT & PATH INITIALIZATION
# ==============================================================================
# Ensure the parent directory of chatbot is on the python path.
# This ensures that absolute imports starting with 'chatbot.' resolve correctly,
# regardless of where the script is executed from.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chatbot.routes import handle_message
from chatbot.logger import logger

def main():
    """
    Main entry point for the Python Chatbot Engine.
    
    This script acts as a Bridge between the Node.js backend (Express) and the 
    Python AI logic. It operates in two modes:
      1. Direct CLI Mode: For testing/debugging via command line arguments.
      2. Standard stdin JSON Mode: Node.js passes the request payload as a JSON 
         string via stdin, and reads the reply from stdout.
    """
    logger.info("Initializing Oghaitong Chatbot Python application wrapper...")
    
    # ==============================================================================
    # 2. INPUT DATA PARSING (CLI OR STDIN)
    # ==============================================================================
    if len(sys.argv) > 1:
        # CLI Mode: Useful for rapid developer testing (e.g. `python app.py "Hello"`)
        message = sys.argv[1]
        logger.info(f"Running in direct CLI mode with input message: '{message}'")
        request_data = {
            "message": message,
            "history": [],
            "session_context": {}
        }
    else:
        # Standard Production Mode: Read stringified JSON payload from standard input stream (stdin)
        logger.info("Awaiting input data from stdin...")
        try:
            input_data = sys.stdin.read().strip()
            if not input_data:
                logger.error("Received empty input from stdin.")
                print(json.dumps({"reply": "Empty message input", "error": True}))
                return
                
            # Parse the incoming JSON string containing user message, conversation history, and products
            request_data = json.loads(input_data)
        except Exception as e:
            logger.error(f"Failed to parse stdin JSON: {e}")
            print(json.dumps({"reply": f"Invalid JSON input: {str(e)}", "error": True}))
            return

    # ==============================================================================
    # 3. MESSAGE PROCESSING & ROUTING
    # ==============================================================================
    try:
        # Route the request through the main message handler to get the final AI response
        response_data = handle_message(request_data)
        
        # Output the stringified JSON response to standard output stream (stdout) so Node.js can read it
        print(json.dumps(response_data))
    except Exception as e:
        logger.error(f"Failed to process chatbot execution: {e}")
        # Graceful fallback error payload so the UI doesn't crash on server/processing exceptions
        print(json.dumps({
            "reply": f"Chatbot execution error: {str(e)}",
            "session_state": {},
            "intent": "ERROR",
            "quick_replies": []
        }))

if __name__ == "__main__":
    main()
