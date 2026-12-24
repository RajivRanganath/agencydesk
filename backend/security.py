from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas
import os
import secrets
import bcrypt

# Without a SECRET_KEY a new random key is made on every start, so restarting signs everyone out.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 # 1 day

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except ValueError:
        return False

def get_password_hash(password: str, rounds: int = 12) -> str:
    salt = bcrypt.gensalt(rounds)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(request: Request, token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        token_data = schemas.TokenData(user_id=user_id)
    except JWTError:
        raise credentials_exception
    
    user = db.query(models.User).filter(models.User.id == token_data.user_id).first()
    if user is None:
        raise credentials_exception
    
    # Check if a specific agency context is provided in headers
    # The client must pass X-Agency-ID to interact with tenant data
    agency_id = request.headers.get("X-Agency-ID")
    if agency_id:
        membership = db.query(models.AgencyMembership).filter(
            models.AgencyMembership.user_id == user.id,
            models.AgencyMembership.agency_id == agency_id
        ).first()
        if not membership:
            raise HTTPException(status_code=403, detail="Not a member of this agency")
        
        # Attach membership info to request state for downstream use
        request.state.agency_id = agency_id
        request.state.role = membership.role
        request.state.client_id = membership.client_id
        
        # VERY IMPORTANT: Enforce RLS by setting postgres variable if possible
        # db.execute(f"SET LOCAL app.current_agency_id = '{agency_id}'")
        
    request.state.user = user
    return user

def get_current_agency_context(request: Request, user: models.User = Depends(get_current_user)):
    if not hasattr(request.state, "agency_id") or not request.state.agency_id:
        raise HTTPException(status_code=400, detail="X-Agency-ID header is missing or invalid")
    return {
        "agency_id": request.state.agency_id,
        "role": request.state.role,
        "client_id": request.state.client_id,
        "user": user
    }
