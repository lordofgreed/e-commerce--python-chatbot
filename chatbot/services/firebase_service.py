import os
import json
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from chatbot.models import Product
from chatbot.logger import logger

# Try importing firebase-admin for standard setups
HAS_FIREBASE_ADMIN = False
try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    HAS_FIREBASE_ADMIN = True
except ImportError:
    HAS_FIREBASE_ADMIN = False


class FirebaseService:
    _db: Any = None
    _config: Optional[Dict[str, Any]] = None

    @classmethod
    def load_config(cls) -> Optional[Dict[str, Any]]:
        """Load Firebase config from the root directory file."""
        if cls._config is not None:
            return cls._config

        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "firebase-applet-config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    cls._config = json.load(f)
                    logger.info(f"Loaded Firebase Applet Config successfully. Project: {cls._config.get('projectId')}")
                    return cls._config
            except Exception as e:
                logger.error(f"Error reading firebase-applet-config.json: {e}")
        return None

    @classmethod
    def get_project_id(cls) -> str:
        """Get project ID from environment or config file."""
        config = cls.load_config()
        if config and "projectId" in config:
            return config["projectId"]
        return os.environ.get("FIREBASE_PROJECT_ID", "nodal-nature-pt3g1")

    @classmethod
    def get_api_key(cls) -> Optional[str]:
        """Get API key from config file."""
        config = cls.load_config()
        if config and "apiKey" in config:
            return config["apiKey"]
        return None

    @classmethod
    def initialize_admin_sdk(cls) -> bool:
        """Initialize official Admin SDK if available."""
        if not HAS_FIREBASE_ADMIN:
            return False

        if cls._db is not None:
            return True

        try:
            # Check if app is already initialized
            try:
                app = firebase_admin.get_app()
            except ValueError:
                # Initialize using default credentials or dummy credentials
                cred = credentials.ApplicationDefault()
                firebase_admin.initialize_app(cred)
                logger.info("Firebase Admin SDK initialized with ApplicationDefault credentials.")
            
            cls._db = firestore.client()
            return True
        except Exception as e:
            logger.warn(f"Standard Firebase Admin SDK initialization failed: {e}. Falling back to REST.")
            return False

    @classmethod
    def parse_firestore_value(cls, val_dict: Any) -> Any:
        """Parses individual typed Firestore REST field values."""
        if not isinstance(val_dict, dict):
            return val_dict
        
        for k, v in val_dict.items():
            if k == "stringValue":
                return str(v)
            elif k == "doubleValue":
                return float(v)
            elif k == "integerValue":
                return int(v)
            elif k == "booleanValue":
                return bool(v)
            elif k == "nullValue":
                return None
            elif k == "mapValue":
                return cls.parse_firestore_fields(v.get("fields") or {})
            elif k == "arrayValue":
                raw_list = v.get("values") or []
                return [cls.parse_firestore_value(item) for item in raw_list]
        return val_dict

    @classmethod
    def parse_firestore_fields(cls, fields_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Parses nested fields dictionary returned from Firestore REST API into flat key-values."""
        parsed = {}
        for key, value in fields_dict.items():
            parsed[key] = cls.parse_firestore_value(value)
        return parsed

    @classmethod
    def query_firestore_rest(cls, collection_path: str) -> List[Dict[str, Any]]:
        """Queries documents using standard library secure HTTP REST API."""
        project_id = cls.get_project_id()
        api_key = cls.get_api_key()
        
        # Build Firestore REST endpoint URL
        url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/{collection_path}"
        if api_key:
            url += f"?key={api_key}"

        logger.info(f"Querying Firestore via REST API: {collection_path}")
        
        try:
            req = urllib.request.Request(
                url,
                headers={"Content-Type": "application/json", "User-Agent": "aistudio-build-python-rest"},
                method="GET"
            )
            with urllib.request.urlopen(req, timeout=6) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                documents = res_data.get("documents") or []
                
                parsed_documents = []
                for doc in documents:
                    doc_fields = doc.get("fields") or {}
                    parsed_doc = cls.parse_firestore_fields(doc_fields)
                    
                    # Extract document ID from path if missing in payload
                    doc_name = doc.get("name") or ""
                    doc_id = doc_name.split("/")[-1] if doc_name else ""
                    if doc_id and "id" not in parsed_doc:
                        parsed_doc["id"] = doc_id
                        
                    parsed_documents.append(parsed_doc)
                
                logger.info(f"Successfully retrieved {len(parsed_documents)} documents from collection '{collection_path}' via REST.")
                return parsed_documents

        except urllib.error.HTTPError as e:
            # Silently log HTTP error (e.g. collection doesn't exist yet or is unseeded)
            logger.warn(f"Firestore REST API HTTPError {e.code} for path '{collection_path}'")
            return []
        except Exception as e:
            logger.warn(f"Firestore REST API communication error for path '{collection_path}': {e}")
            return []

    @classmethod
    def get_products(cls) -> List[Dict[str, Any]]:
        """Fetches live product catalog from Firebase Firestore."""
        if cls.initialize_admin_sdk():
            try:
                docs = cls._db.collection("products").stream()
                products = []
                for doc in docs:
                    data = doc.to_dict()
                    if "id" not in data:
                        data["id"] = doc.id
                    products.append(data)
                return products
            except Exception as e:
                logger.warn(f"Admin SDK product stream failed: {e}. Trying REST.")

        return cls.query_firestore_rest("products")

    @classmethod
    def get_faqs(cls) -> List[Dict[str, Any]]:
        """Fetches customer service FAQs from Firebase Firestore."""
        if cls.initialize_admin_sdk():
            try:
                docs = cls._db.collection("faqs").stream()
                faqs = []
                for doc in docs:
                    data = doc.to_dict()
                    if "id" not in data:
                        data["id"] = doc.id
                    faqs.append(data)
                return faqs
            except Exception as e:
                logger.warn(f"Admin SDK FAQ stream failed: {e}. Trying REST.")

        return cls.query_firestore_rest("faqs")

    @classmethod
    def get_store_info(cls) -> Optional[Dict[str, Any]]:
        """Fetches e-commerce store settings and policies from Firebase Firestore."""
        if cls.initialize_admin_sdk():
            try:
                docs = cls._db.collection("store_info").limit(1).stream()
                for doc in docs:
                    data = doc.to_dict()
                    if "id" not in data:
                        data["id"] = doc.id
                    return data
            except Exception as e:
                logger.warn(f"Admin SDK store_info failed: {e}. Trying REST.")

        docs = cls.query_firestore_rest("store_info")
        return docs[0] if docs else None
