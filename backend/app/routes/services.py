import glob
import os
import time
from datetime import datetime, timezone

import redis
from celery import Celery
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.security.dependencies import admin_required

router = APIRouter(prefix="/admin", tags=["Services"])

BACKUP_DIR = "/opt/assayer-enterprise/backups"


def _redis_params():
    return (
        os.getenv("REDIS_HOST", "redis"),
        os.environ.get("REDIS_PASSWORD", ""),
    )


def _timed(name, role, fn):
    start = time.perf_counter()
    try:
        status, detail = fn()
    except Exception as exc:
        status, detail = "down", type(exc).__name__
    return {
        "name": name,
        "role": role,
        "status": status,
        "detail": detail,
        "ms": round((time.perf_counter() - start) * 1000),
    }


def _check_db(db):
    db.execute(text("SELECT 1"))
    return "ok", "Query succeeded"


def _check_redis():
    host, password = _redis_params()
    client = redis.Redis(
        host=host, port=6379, password=password,
        socket_connect_timeout=2, socket_timeout=2,
    )
    client.ping()
    return "ok", "PING succeeded"


def _check_worker():
    host, password = _redis_params()
    app = Celery(
        "assayer-probe",
        broker=f"redis://:{password}@{host}:6379/0",
    )
    app.conf.broker_connection_max_retries = 1
    app.conf.broker_connection_timeout = 2
    try:
        replies = app.control.inspect(timeout=2).ping() or {}
    finally:
        app.close()
    if not replies:
        return "down", "No worker replied"
    return "ok", f"{len(replies)} worker(s) responding"


def _check_backups():
    files = [
        f for f in glob.glob(os.path.join(BACKUP_DIR, "*database*.sql"))
        if os.path.isfile(f) and os.path.getsize(f) > 1024
    ]
    if not files:
        return "down", "No valid database dump found"
    newest = max(os.path.getmtime(f) for f in files)
    hours = (time.time() - newest) / 3600
    if hours > 36:
        return "down", f"Newest database dump {hours:.1f} hours old"
    return "ok", f"Newest database dump {hours:.1f} hours old"


@router.get("/services")
def services(
    admin: dict = Depends(admin_required),
    db: Session = Depends(get_db),
):
    inferred = "Reachable: you loaded this page through it"
    items = [
        {"name": "Cloudflare Tunnel", "role": "Public access", "status": "ok",
         "detail": inferred, "ms": None},
        {"name": "Nginx", "role": "Gateway / reverse proxy", "status": "ok",
         "detail": inferred, "ms": None},
        {"name": "Frontend", "role": "Web interface", "status": "ok",
         "detail": inferred, "ms": None},
        {"name": "API", "role": "FastAPI backend", "status": "ok",
         "detail": "Responding", "ms": 0},
        _timed("PostgreSQL", "Users and audit log", lambda: _check_db(db)),
        _timed("Redis", "Broker and login sessions", _check_redis),
        _timed("Celery worker", "Background tasks", _check_worker),
        _timed("Backups", "Newest backup age", _check_backups),
    ]
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "services": items,
    }
