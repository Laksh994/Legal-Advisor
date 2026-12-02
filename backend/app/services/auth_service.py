
import secrets
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import bcrypt
import logging

from app.models.database import User, VerificationToken
from app.core.config import settings

logger = logging.getLogger(__name__)


class AuthService:
    """Handles authentication and email verification operations"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode(), salt).decode()
    
    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    
    @staticmethod
    def generate_token(length: int = 32) -> str:
        """Generate a secure random token"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def register_user(db: Session, email: str, name: str, password: str) -> dict:
        """
        Register a new user and create a verification token.
        
        Returns:
            dict: {"success": bool, "message": str, "user_id": int or None, "token": str or None}
        """
        try:
            
            existing_user = db.query(User).filter(User.email == email).first()
            if existing_user:
                return {
                    "success": False,
                    "message": "Email already registered",
                    "user_id": None,
                    "token": None
                }
            
            
            password_hash = AuthService.hash_password(password)
            user = User(
                email=email,
                name=name,
                password_hash=password_hash,
                is_verified=False
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            
            
            token = AuthService.generate_token()
            expires_at = datetime.utcnow() + timedelta(hours=24)
            
            verification_token = VerificationToken(
                user_id=user.id,
                token=token,
                expires_at=expires_at
            )
            db.add(verification_token)
            db.commit()
            
            return {
                "success": True,
                "message": "User registered successfully. Verification email sent.",
                "user_id": user.id,
                "token": token
            }
        
        except IntegrityError as e:
            db.rollback()
            logger.error(f"Database integrity error during registration: {e}")
            return {
                "success": False,
                "message": "Error during registration",
                "user_id": None,
                "token": None
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error registering user: {e}")
            return {
                "success": False,
                "message": "Error registering user",
                "user_id": None,
                "token": None
            }
    
    @staticmethod
    def login_user(db: Session, email: str, password: str) -> dict:
        """
        Authenticate a user with email and password.
        
        Returns:
            dict: {"success": bool, "message": str, "user_id": int or None, "is_verified": bool}
        """
        try:
            user = db.query(User).filter(User.email == email).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "user_id": None,
                    "is_verified": False
                }
            
            if not AuthService.verify_password(password, user.password_hash):
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "user_id": None,
                    "is_verified": False
                }
            
            return {
                "success": True,
                "message": "Login successful",
                "user_id": user.id,
                "is_verified": user.is_verified,
                "email": user.email,
                "name": user.name
            }
        
        except Exception as e:
            logger.error(f"Error during login: {e}")
            return {
                "success": False,
                "message": "Error during login",
                "user_id": None,
                "is_verified": False
            }
    
    @staticmethod
    def verify_email(db: Session, token: str) -> dict:
        """
        Verify a user's email using a verification token.
        
        Returns:
            dict: {"success": bool, "message": str, "user_id": int or None}
        """
        try:
            verification_token = db.query(VerificationToken).filter(
                VerificationToken.token == token
            ).first()
            
            if not verification_token:
                return {
                    "success": False,
                    "message": "Invalid verification token",
                    "user_id": None
                }
            
            if verification_token.is_used:
                return {
                    "success": False,
                    "message": "Token already used",
                    "user_id": None
                }
            
            if datetime.utcnow() > verification_token.expires_at:
                return {
                    "success": False,
                    "message": "Token has expired",
                    "user_id": None
                }
            
            
            user = verification_token.user
            user.is_verified = True
            verification_token.is_used = True
            
            db.commit()
            
            return {
                "success": True,
                "message": "Email verified successfully",
                "user_id": user.id
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error verifying email: {e}")
            return {
                "success": False,
                "message": "Error verifying email",
                "user_id": None
            }
    
    @staticmethod
    def send_verification_email(email: str, token: str, name: str = "User") -> bool:
        """
        Send a verification email to the user.
        
        Note: Configure SMTP settings in environment variables:
            - EMAIL_SENDER: sender email address
            - EMAIL_PASSWORD: sender email password
            - SMTP_SERVER: SMTP server address
            - SMTP_PORT: SMTP server port
        """
        try:
            sender_email = getattr(settings, 'EMAIL_SENDER', None)
            sender_password = getattr(settings, 'EMAIL_PASSWORD', None)
            smtp_server = getattr(settings, 'SMTP_SERVER', 'smtp.gmail.com')
            smtp_port = getattr(settings, 'SMTP_PORT', 587)
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
            
            if not sender_email or not sender_password:
                logger.warning("Email service not configured. Skipping email send.")
                return False
            
            
            verification_link = f"{frontend_url}/verify-email?token={token}"
            
            
            message = MIMEMultipart("alternative")
            message["Subject"] = "Verify Your Email - AI Legal Advisor"
            message["From"] = sender_email
            message["To"] = email
            
            
            text = f"""\
            Hi {name},
            
            Welcome to AI Legal Advisor!
            
            Please verify your email by clicking the link below:
            {verification_link}
            
            This link will expire in 24 hours.
            
            Best regards,
            AI Legal Advisor Team
            """
            
            
            html = f"""\
            <html>
              <body>
                <h2>Welcome to AI Legal Advisor!</h2>
                <p>Hi {name},</p>
                <p>Please verify your email by clicking the button below:</p>
                <p>
                  <a href="{verification_link}" style="background-color: #667eea; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    Verify Email
                  </a>
                </p>
                <p>Or copy and paste this link in your browser:</p>
                <p>{verification_link}</p>
                <p style="color: #999; font-size: 12px;">This link will expire in 24 hours.</p>
              </body>
            </html>
            """
            
            part1 = MIMEText(text, "plain")
            part2 = MIMEText(html, "html")
            message.attach(part1)
            message.attach(part2)
            
    
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, email, message.as_string())
            
            logger.info(f"Verification email sent to {email}")
            return True
        
        except Exception as e:
            logger.error(f"Error sending verification email: {e}")
            return False
    
    @staticmethod
    def resend_verification_token(db: Session, user_id: int) -> dict:
        """
        Generate a new verification token for a user and send it via email.
        
        Returns:
            dict: {"success": bool, "message": str, "token": str or None}
        """
        try:
            user = db.query(User).filter(User.id == user_id).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "token": None
                }
            
            if user.is_verified:
                return {
                    "success": False,
                    "message": "User is already verified",
                    "token": None
                }
            
            
            old_tokens = db.query(VerificationToken).filter(
                VerificationToken.user_id == user_id,
                VerificationToken.is_used == False
            ).all()
            for token in old_tokens:
                token.is_used = True
            
            
            new_token = AuthService.generate_token()
            expires_at = datetime.utcnow() + timedelta(hours=24)
            
            verification_token = VerificationToken(
                user_id=user_id,
                token=new_token,
                expires_at=expires_at
            )
            db.add(verification_token)
            db.commit()
            
            
            AuthService.send_verification_email(user.email, new_token, user.name)
            
            return {
                "success": True,
                "message": "Verification token resent",
                "token": new_token
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error resending verification token: {e}")
            return {
                "success": False,
                "message": "Error resending token",
                "token": None
            }
