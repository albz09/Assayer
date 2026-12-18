import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
import redis
from fastapi import APIRouter, HTTPException, Request, Response, status

router = APIRouter(prefix="/auth", tags=["auth-refresh"])

REFRESH_COOKIE = "assayer_refresh_token"
REFRESH_TTL_SECONDS = 7 * 24 * 60 * 60


def _redis_client():
    redis_url = os.getenv("REDIS_URL")

    if not redis_url:
        redis_host = os.getenv("REDIS_HOST", "redis")
        redis_port = os.getenv("REDIS_PORT", "6379")
        redis_db = os.getenv("REDIS_DB", "0")
        redis_password = os.getenv("REDIS_PASSWORD")

        if redis_password:
            redis_url = (
                f"redis://:{redis_password}"
                f"@{redis_host}:{redis_port}/{redis_db}"
            )
        else:
            redis_url = f"redis://{redis_host}:{redis_port}/{redis_db}"

    return redis.Redis.from_url(redis_url, decode_responses=True)


def _jwt_secret() -> str:
    return os.getenv("JWT_SECRET_KEY", "change-this-secret")


def _jwt_algorithm() -> str:
    return os.getenv("JWT_ALGORITHM", "HS256")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    expires_in = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))

    payload = {
        "sub": str(subject),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_in)).timestamp()),
        "jti": uuid.uuid4().hex,
    }

    return jwt.encode(
        payload,
        _jwt_secret(),
        algorithm=_jwt_algorithm(),
    )


def create_refresh_token(subject: str) -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    expires_days = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    jti = uuid.uuid4().hex

    payload = {
        "sub": str(subject),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=expires_days)).timestamp()),
        "jti": jti,
    }

    token = jwt.encode(
        payload,
        _jwt_secret(),
        algorithm=_jwt_algorithm(),
    )

    client = _redis_client()
    client.setex(
        f"refresh:{jti}",
        REFRESH_TTL_SECONDS,
        _hash_token(token),
    )

    return token, jti


def set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/api/auth",
        max_age=REFRESH_TTL_SECONDS,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE,
        path="/api/auth",
    )


def _decode_refresh_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            _jwt_secret(),
            algorithms=[_jwt_algorithm()],
            options={"require": ["exp", "sub", "type", "jti"]},
        )
    except jwt.ExpiredSignatureError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        ) from error
    except jwt.PyJWTError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        ) from error

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    return payload


@router.post("/refresh")
async def refresh(request: Request, response: Response):
    refresh_token = request.cookies.get(REFRESH_COOKIE)

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )

    payload = _decode_refresh_token(refresh_token)
    jti = payload["jti"]
    subject = payload["sub"]

    client = _redis_client()
    redis_key = f"refresh:{jti}"

    if not client.exists(redis_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token revoked or invalid",
        )

    # Rotate: remove old refresh token and issue a new one.
    client.delete(redis_key)

    new_access_token = create_access_token(subject)
    new_refresh_token, new_jti = create_refresh_token(subject)

    set_refresh_cookie(response, new_refresh_token)

    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "expires_in": int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
        )
        * 60,
    }


@router.post("/logout")
async def logout(request: Request, response: Response):
    refresh_token = request.cookies.get(REFRESH_COOKIE)

    if refresh_token:
        try:
            payload = _decode_refresh_token(refresh_token)
            jti = payload.get("jti")

            if jti:
                _redis_client().delete(f"refresh:{jti}")
        except Exception:
            pass

    clear_refresh_cookie(response)

    return {"detail": "Logged out"}
