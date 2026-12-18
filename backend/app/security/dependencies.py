import os

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
SECRET = os.getenv("JWT_SECRET")


def current_user(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])

        if payload.get("token_type") != "access":
            raise JWTError()

        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication")


def admin_required(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")

    return user
