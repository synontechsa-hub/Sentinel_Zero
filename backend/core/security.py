import os
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from passlib.context import CryptContext
from backend.core.config import settings

# Argon2id for secure password hashing
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# JWT Configuration (Using HS256 for simplicity in MVP, but structured for RS256 transition)
# In a full production system, settings.secret_key would be a private key
ALGORITHM = "HS256"

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(user_id: uuid.UUID, expires_delta: timedelta = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=1440) # 24 hours
        
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": "sentinel_zero"
    }
    
    encoded_jwt = jwt.encode(to_encode, os.getenv("SECRET_KEY", "sentinel_secret_dev_key_123"), algorithm=ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, os.getenv("SECRET_KEY", "sentinel_secret_dev_key_123"), algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
