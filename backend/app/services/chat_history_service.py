import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.database import ChatHistory, User

logger = logging.getLogger(__name__)


class ChatHistoryService:
    """Manages chat history operations"""
    
    @staticmethod
    def get_user_chat_history(db: Session, user_id: int, limit: int = 50, session_id: str = None) -> list:
        """
        Retrieve chat history for a user.
        
        Args:
            db: Database session
            user_id: ID of the user
            limit: Maximum number of messages to retrieve
            session_id: Optional session ID to filter by specific conversation
        
        Returns:
            list: List of chat messages sorted by timestamp (oldest first)
        """
        try:
            query = db.query(ChatHistory).filter(ChatHistory.user_id == user_id)
            
            if session_id:
                query = query.filter(ChatHistory.session_id == session_id)
            
            messages = query.order_by(ChatHistory.created_at.asc()).limit(limit).all()
            
            result = []
            for msg in messages:
                message_dict = {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.message,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    "session_id": msg.session_id
                }
                
                # Parse sources if available
                if msg.sources:
                    try:
                        message_dict["sources"] = json.loads(msg.sources)
                    except (json.JSONDecodeError, TypeError):
                        message_dict["sources"] = []
                else:
                    message_dict["sources"] = []
                
                result.append(message_dict)
            
            return result
        
        except Exception as e:
            logger.error(f"Error retrieving chat history: {e}")
            return []
    
    @staticmethod
    def save_chat_message(
        db: Session,
        user_id: int,
        role: str,
        message: str,
        sources: list = None,
        session_id: str = None
    ) -> dict:
        """
        Save a chat message to the database.
        
        Args:
            db: Database session
            user_id: ID of the user
            role: 'user' or 'assistant'
            message: The message content
            sources: Optional list of source documents
            session_id: Optional session ID for grouping conversations
        
        Returns:
            dict: {"success": bool, "message_id": int or None, "error": str or None}
        """
        try:
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return {
                    "success": False,
                    "message_id": None,
                    "error": "User not found"
                }
            
            
            sources_json = None
            if sources:
                try:
                    sources_json = json.dumps(sources)
                except (TypeError, ValueError):
                    logger.warning("Could not serialize sources to JSON")
            
            
            chat_message = ChatHistory(
                user_id=user_id,
                session_id=session_id,
                role=role,
                message=message,
                sources=sources_json
            )
            
            db.add(chat_message)
            db.commit()
            db.refresh(chat_message)
            
            return {
                "success": True,
                "message_id": chat_message.id,
                "error": None
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error saving chat message: {e}")
            return {
                "success": False,
                "message_id": None,
                "error": str(e)
            }
    
    @staticmethod
    def get_recent_context(db: Session, user_id: int, num_messages: int = 5) -> list:
        """
        Get the most recent chat messages for context.
        Useful for providing recent context to the LLM.
        
        Args:
            db: Database session
            user_id: ID of the user
            num_messages: Number of recent messages to retrieve
        
        Returns:
            list: List of recent messages in format: [{"role": "user/assistant", "content": "message"}]
        """
        try:
            messages = db.query(ChatHistory).filter(
                ChatHistory.user_id == user_id
            ).order_by(ChatHistory.created_at.desc()).limit(num_messages).all()
            
            
            messages.reverse()
            
            result = []
            for msg in messages:
                result.append({
                    "role": msg.role,
                    "content": msg.message
                })
            
            return result
        
        except Exception as e:
            logger.error(f"Error getting recent context: {e}")
            return []
    
    @staticmethod
    def get_session_summary(db: Session, user_id: int, session_id: str) -> dict:
        """
        Get a summary of a chat session.
        
        Args:
            db: Database session
            user_id: ID of the user
            session_id: The session ID
        
        Returns:
            dict: Summary containing message count, time range, etc.
        """
        try:
            messages = db.query(ChatHistory).filter(
                ChatHistory.user_id == user_id,
                ChatHistory.session_id == session_id
            ).order_by(ChatHistory.created_at).all()
            
            if not messages:
                return {
                    "session_id": session_id,
                    "message_count": 0,
                    "start_time": None,
                    "end_time": None,
                    "user_messages": 0,
                    "assistant_messages": 0
                }
            
            user_msg_count = sum(1 for msg in messages if msg.role == "user")
            assistant_msg_count = sum(1 for msg in messages if msg.role == "assistant")
            
            return {
                "session_id": session_id,
                "message_count": len(messages),
                "start_time": messages[0].created_at.isoformat() if messages else None,
                "end_time": messages[-1].created_at.isoformat() if messages else None,
                "user_messages": user_msg_count,
                "assistant_messages": assistant_msg_count
            }
        
        except Exception as e:
            logger.error(f"Error getting session summary: {e}")
            return None
    
    @staticmethod
    def get_user_sessions(db: Session, user_id: int) -> list:
        """
        Get all unique sessions for a user.
        
        Args:
            db: Database session
            user_id: ID of the user
        
        Returns:
            list: List of session IDs
        """
        try:
            sessions = db.query(ChatHistory.session_id).filter(
                ChatHistory.user_id == user_id,
                ChatHistory.session_id.isnot(None)
            ).distinct().all()
            
            return [session[0] for session in sessions if session[0]]
        
        except Exception as e:
            logger.error(f"Error getting user sessions: {e}")
            return []
    
    @staticmethod
    def delete_message(db: Session, user_id: int, message_id: int) -> dict:
        """
        Delete a specific chat message.
        
        Args:
            db: Database session
            user_id: ID of the user (for authorization)
            message_id: ID of the message to delete
        
        Returns:
            dict: {"success": bool, "error": str or None}
        """
        try:
            message = db.query(ChatHistory).filter(
                ChatHistory.id == message_id,
                ChatHistory.user_id == user_id
            ).first()
            
            if not message:
                return {
                    "success": False,
                    "error": "Message not found or unauthorized"
                }
            
            db.delete(message)
            db.commit()
            
            return {
                "success": True,
                "error": None
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting message: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def clear_user_history(db: Session, user_id: int, session_id: str = None) -> dict:
        """
        Clear chat history for a user or specific session.
        
        Args:
            db: Database session
            user_id: ID of the user
            session_id: Optional specific session to clear
        
        Returns:
            dict: {"success": bool, "deleted_count": int}
        """
        try:
            query = db.query(ChatHistory).filter(ChatHistory.user_id == user_id)
            
            if session_id:
                query = query.filter(ChatHistory.session_id == session_id)
            
            deleted_count = query.delete()
            db.commit()
            
            return {
                "success": True,
                "deleted_count": deleted_count
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error clearing history: {e}")
            return {
                "success": False,
                "deleted_count": 0
            }
