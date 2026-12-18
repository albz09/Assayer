from getpass import getpass

from app.database import Base, SessionLocal, engine
from app.models.users import User
from app.security.mfa import generate_secret
from app.security.security import hash_password

Base.metadata.create_all(bind=engine)

username = input("Admin username: ").strip()
password = getpass("Admin password: ")

if not username or not password:
    raise SystemExit("Username and password are required.")

if len(password.encode("utf-8")) > 72:
    raise SystemExit(
        "Password must be 72 bytes or fewer for bcrypt. "
        "Use a shorter passphrase."
    )

db = SessionLocal()

try:
    if db.query(User).filter(User.username == username).first():
        raise SystemExit("That username already exists.")

    admin = User(
        username=username,
        password_hash=hash_password(password),
        role="admin",
        mfa_secret=generate_secret(),
        mfa_enabled=False,
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    print()
    print("ADMIN CREATED")
    print(f"Username: {admin.username}")
    print(f"MFA secret: {admin.mfa_secret}")
finally:
    db.close()
