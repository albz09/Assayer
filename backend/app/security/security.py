import os
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import jwt

JWT_SECRET = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
ACCESS_MINUTES = 30
REFRESH_DAYS = 7


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError(
            "Password must be 72 bytes or fewer for bcrypt. "
            "Use a shorter passphrase."
        )

    return bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed.encode("utf-8"),
        )
    except ValueError:
        return False


def create_token(data: dict, days: int = 0, minutes: int = 30) -> str:
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(
        days=days,
        minutes=minutes,
    )
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)


def create_access_token(data: dict) -> str:
    return create_token(
        {**data, "token_type": "access"},
        minutes=ACCESS_MINUTES,
    )


def create_refresh_token(data: dict) -> str:
    return create_token(
        {**data, "token_type": "refresh"},
        days=REFRESH_DAYS,
    )
