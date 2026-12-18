import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import unquote

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.engine import make_url

from app.security.dependencies import admin_required

router = APIRouter(prefix="/backups", tags=["Backups"])

BACKUP_DIR = "/opt/assayer-enterprise/backups"


def database_settings():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise HTTPException(
            status_code=500,
            detail="DATABASE_URL is not configured.",
        )

    url = make_url(database_url)

    if not url.host or not url.database:
        raise HTTPException(
            status_code=500,
            detail="DATABASE_URL is invalid.",
        )

    return {
        "host": url.host,
        "port": url.port or 5432,
        "username": url.username,
        "password": unquote(url.password or ""),
        "database": url.database,
    }


def run_command(command, input_data=None):
    settings = database_settings()
    environment = os.environ.copy()
    environment["PGPASSWORD"] = settings["password"]

    try:
        result = subprocess.run(
            command,
            input=input_data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            timeout=600,
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="PostgreSQL client tools are not installed in the API container.",
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="Database operation timed out.",
        )

    if result.returncode != 0:
        error = result.stderr.decode("utf-8", errors="replace").strip()
        raise HTTPException(
            status_code=500,
            detail=error or "Database operation failed.",
        )

    return result


@router.post("/create")
def create_backup(admin: dict = Depends(admin_required)):
    os.makedirs(BACKUP_DIR, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"assayer-database-{timestamp}.sql"
    path = os.path.join(BACKUP_DIR, filename)

    settings = database_settings()

    command = [
        "pg_dump",
        f"--host={settings['host']}",
        f"--port={settings['port']}",
        f"--username={settings['username']}",
        "--no-owner",
        "--no-privileges",
        "--clean",
        "--if-exists",
        settings["database"],
    ]

    try:
        result = run_command(command)
    except HTTPException:
        if os.path.exists(path):
            os.remove(path)
        raise

    with open(path, "wb") as output:
        output.write(result.stdout)

    return {"message": "Backup created", "filename": filename}


@router.get("")
def list_backups(admin: dict = Depends(admin_required)):
    os.makedirs(BACKUP_DIR, exist_ok=True)

    backups = []

    for filename in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if filename.endswith(".sql"):
            path = os.path.join(BACKUP_DIR, filename)
            backups.append(
                {
                    "filename": filename,
                    "size_bytes": os.path.getsize(path),
                }
            )

    return backups


@router.get("/{filename}/download")
def download_backup(
    filename: str,
    admin: dict = Depends(admin_required),
):
    safe_name = os.path.basename(filename)
    path = os.path.join(BACKUP_DIR, safe_name)

    if not safe_name.endswith(".sql") or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Backup not found")

    return FileResponse(
        path,
        filename=safe_name,
        media_type="application/sql",
    )


@router.post("/restore")
def restore_backup(
    file: UploadFile = File(...),
    admin: dict = Depends(admin_required),
):
    filename = os.path.basename(file.filename or "")

    if not filename.endswith(".sql"):
        raise HTTPException(
            status_code=400,
            detail="Only a .sql database backup can be restored.",
        )

    data = file.file.read()

    if not data:
        raise HTTPException(status_code=400, detail="Backup file is empty.")

    settings = database_settings()

    command = [
        "psql",
        "--single-transaction",
        "-v",
        "ON_ERROR_STOP=1",
        f"--host={settings['host']}",
        f"--port={settings['port']}",
        f"--username={settings['username']}",
        "--dbname",
        settings["database"],
    ]

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    safety = run_command([
        "pg_dump",
        f"--host={settings['host']}",
        f"--port={settings['port']}",
        f"--username={settings['username']}",
        "--no-owner", "--no-privileges", "--clean", "--if-exists",
        settings["database"],
    ])
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(os.path.join(BACKUP_DIR, f"pre-restore-{stamp}.sql"), "wb") as out:
        out.write(safety.stdout)

    run_command(command, input_data=data)

    return {"message": "Backup restored"}
