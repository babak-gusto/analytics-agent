"""
Session Management

Handles:
- Session ID generation (format: session_YYYYMMDD_<8_hex>)
- Session persistence (thread IDs, conversation state)
- Audit logging to chat_logs.jsonl
"""

import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages conversation sessions and audit logging"""
    
    def __init__(self, log_path: str = "./chat_logs.jsonl"):
        self.log_path = Path(log_path)
        self.sessions: Dict[str, Dict] = {}  # session_id -> {thread_id, created_at, ...}
        
        # Ensure log file exists
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_path.exists():
            self.log_path.touch()
    
    def generate_session_id(self) -> str:
        """
        Generate unique session ID.
        
        Format: session_YYYYMMDD_<8_hex>
        Example: session_20251014_a3f8c2d1
        """
        date_str = datetime.now().strftime("%Y%m%d")
        random_hex = uuid.uuid4().hex[:8]
        return f"session_{date_str}_{random_hex}"
    
    def create_session(self, session_id: str, thread_id: str) -> Dict:
        """Create a new session"""
        session_data = {
            "session_id": session_id,
            "thread_id": thread_id,
            "created_at": datetime.now().isoformat(),
            "message_count": 0
        }
        self.sessions[session_id] = session_data
        logger.info(f"Created session: {session_id} with thread: {thread_id}")
        return session_data
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session data"""
        return self.sessions.get(session_id)
    
    def update_session(self, session_id: str, updates: Dict):
        """Update session data"""
        if session_id in self.sessions:
            self.sessions[session_id].update(updates)
    
    def delete_session(self, session_id: str):
        """Delete a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Deleted session: {session_id}")
    
    async def log_interaction(
        self,
        session_id: str,
        user_prompt: str,
        ai_response: str,
        metadata: Optional[Dict] = None
    ):
        """
        Log conversation to audit file.
        
        Format (JSONL):
        {
            "chat_id": "session_20251014_a3f8c2d1",
            "user_prompt": "What is revenue?",
            "ai_response": "Revenue for Q3 is...",
            "timestamp": "2025-10-14T10:30:45.123456",
            "metadata": {...}
        }
        """
        log_entry = {
            "chat_id": session_id,
            "user_prompt": user_prompt,
            "ai_response": ai_response,
            "timestamp": datetime.now().isoformat(),
        }
        
        if metadata:
            log_entry["metadata"] = metadata
        
        # Append to JSONL file
        try:
            with open(self.log_path, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
            logger.debug(f"Logged interaction for session: {session_id}")
        except Exception as e:
            logger.error(f"Failed to log interaction: {e}")


