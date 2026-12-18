from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.users import User
from app.security.dependencies import current_user
from app.security.mfa import generate_uri, verify_code
from app.security.security import create_access_token, verify_password
from app.token_refresh import create_refresh_token, set_refresh_cookie

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str
    password: str
    mfa_code: str | None = None


@router.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
    response: Response = None,
):
    user = db.query(User).filter(User.username == data.username).first()

    if not user or not user.active:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if user.mfa_enabled:
        if not data.mfa_code or not verify_code(
            user.mfa_secret,
            data.mfa_code,
        ):
            raise HTTPException(status_code=401, detail="Invalid MFA code")

        return issue_tokens(user, response)

    if not data.mfa_code:
        return {
            "mfa_enrollment_required": True,
            "mfa_secret": user.mfa_secret,
            "otpauth_uri": generate_uri(user.username, user.mfa_secret),
        }

    if not verify_code(user.mfa_secret, data.mfa_code):
        raise HTTPException(status_code=401, detail="Invalid MFA code")

    user.mfa_enabled = True
    db.commit()

    return issue_tokens(user, response)


def issue_tokens(user: User, response: Response):
    claims = {
        "sub": user.username,
        "role": user.role,
    }

    refresh_token, _ = create_refresh_token(user.username)
    set_refresh_cookie(response, refresh_token)

    return {
        "access_token": create_access_token(claims),
        "token_type": "bearer",
        "mfa_enabled": True,
    }


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return user
