import logging
import sys

# Configure standard logging to output to stderr so stdout remains clean for JSON data exchange
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr)
    ]
)

logger = logging.getLogger("OghaitongChatbot")
