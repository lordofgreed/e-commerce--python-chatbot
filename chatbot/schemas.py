from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from chatbot.models import Product, Order, Profile, ChatSession

@dataclass
class ChatRequest:
    message: str
    history: List[Dict[str, str]] = field(default_factory=list)
    session_context: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ChatRequest":
        return cls(
            message=d.get("message", "").strip(),
            history=d.get("history") or [],
            session_context=d.get("session_context") or d.get("sessionContext") or {}
        )

@dataclass
class ChatResponse:
    reply: str
    session_state: Dict[str, Any]
    intent: str
    quick_replies: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reply": self.reply,
            "session_state": self.session_state,
            "intent": self.intent,
            "quick_replies": self.quick_replies
        }
