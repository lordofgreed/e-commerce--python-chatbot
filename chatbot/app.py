import sys
import json
import os

# Ensure the parent directory of chatbot is on the python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chatbot.routes import handle_message
from chatbot.logger import logger

def main():
    logger.info("Initializing Oghaitong Chatbot Python application wrapper...")
    
    # Read message from command line argument if present
    if len(sys.argv) > 1:
        # Simple argument mode for quick debugging/testing
        message = sys.argv[1]
        logger.info(f"Running in direct CLI mode with input message: '{message}'")
        request_data = {
            "message": message,
            "history": [],
            "session_context": {}
        }
    else:
        # Standard stdin JSON mode
        logger.info("Awaiting input data from stdin...")
        try:
            input_data = sys.stdin.read().strip()
            if not input_data:
                logger.error("Received empty input from stdin.")
                print(json.dumps({"reply": "Empty message input", "error": True}))
                return
                
            request_data = json.loads(input_data)
        except Exception as e:
            logger.error(f"Failed to parse stdin JSON: {e}")
            print(json.dumps({"reply": f"Invalid JSON input: {str(e)}", "error": True}))
            return

    # Process message and output response
    try:
        response_data = handle_message(request_data)
        print(json.dumps(response_data))
    except Exception as e:
        logger.error(f"Failed to process chatbot execution: {e}")
        print(json.dumps({
            "reply": f"Chatbot execution error: {str(e)}",
            "session_state": {},
            "intent": "ERROR",
            "quick_replies": []
        }))

if __name__ == "__main__":
    main()
