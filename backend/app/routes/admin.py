from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.models.users import User
from app.security.dependencies import admin_required
from app.security.mfa import generate_secret, generate_uri, verify_code
from app.security.security import hash_password

router = APIRouter(prefix="/admin", tags=["Administration"])


class CreateUser(BaseModel):
    username: str
    password: str
    role: str = "viewer"


class RoleChange(BaseModel):
    role: str


class PasswordReset(BaseModel):
    password: str


class MfaCode(BaseModel):
    mfa_code: str


@router.get("/dashboard")
def dashboard(
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    from datetime import datetime, timedelta, timezone

    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo("Australia/Sydney")
    except Exception:
        tz = timezone(timedelta(hours=10))

    now_local = datetime.now(tz)
    start_local = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    start_utc = start_local.astimezone(timezone.utc).replace(tzinfo=None)

    runs_ok = db.query(AuditLog).filter(
        AuditLog.action.like("Assay run%"),
        AuditLog.status == "SUCCESS",
    )
    runs_today = runs_ok.filter(AuditLog.created_at >= start_utc).count()
    high_today = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "Assay run (HIGH)",
            AuditLog.status == "SUCCESS",
            AuditLog.created_at >= start_utc,
        )
        .count()
    )

    return {
        "status": "online",
        "user": admin["sub"],
        "documents_today": runs_today * 2,
        "high_risk_today": high_today,
        "reports_total": runs_ok.count(),
    }


@router.get("/users")
def list_users(
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "active": user.active,
            "mfa_enabled": user.mfa_enabled,
        }
        for user in db.query(User).all()
    ]


@router.post("/users")
def create_user(
    data: CreateUser,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="User already exists")

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        role=data.role,
        mfa_secret=generate_secret(),
    )

    db.add(user)
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Created user {data.username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": "User created"}


@router.put("/users/{user_id}/role")
def change_role(
    user_id: int,
    data: RoleChange,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = data.role
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Changed role for {user.username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": "Role updated"}


@router.put("/users/{user_id}/password")
def reset_password(
    user_id: int,
    data: PasswordReset,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if len(data.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must be 72 bytes or fewer for bcrypt.",
        )

    user.password_hash = hash_password(data.password)
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Reset password for {user.username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": "Password reset"}


@router.put("/users/{user_id}/status")
def toggle_user(
    user_id: int,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.active = not user.active
    db.commit()

    return {"active": user.active}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.username == admin["sub"]:
        raise HTTPException(
            status_code=400,
            detail="You cannot delete your own account.",
        )

    username = user.username
    db.delete(user)
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Deleted user {username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": "User deleted"}


@router.post("/users/{user_id}/mfa/setup")
def setup_mfa(
    user_id: int,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.mfa_secret = generate_secret()
    user.mfa_enabled = False
    db.commit()

    return {
        "user_id": user.id,
        "username": user.username,
        "otpauth_uri": generate_uri(user.username, user.mfa_secret),
    }


@router.post("/users/{user_id}/mfa/confirm")
def confirm_mfa(
    user_id: int,
    data: MfaCode,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.mfa_secret:
        raise HTTPException(status_code=400, detail="MFA setup has not started")

    if not verify_code(user.mfa_secret, data.mfa_code):
        raise HTTPException(status_code=400, detail="Invalid MFA code")

    user.mfa_enabled = True
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Enabled MFA for {user.username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": f"MFA enabled for {user.username}"}


@router.post("/users/{user_id}/mfa/reset")
def reset_mfa(
    user_id: int,
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.mfa_secret = generate_secret()
    user.mfa_enabled = False
    db.add(
        AuditLog(
            username=admin["sub"],
            action=f"Reset MFA for {user.username}",
            status="SUCCESS",
        )
    )
    db.commit()

    return {"message": "MFA reset"}
