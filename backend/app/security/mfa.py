import pyotp


def generate_secret() -> str:
    return pyotp.random_base32()


def generate_uri(username: str, secret: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(
        name=username,
        issuer_name="Assayer Enterprise",
    )


def verify_code(secret: str, code: str) -> bool:
    return pyotp.TOTP(secret).verify(code)
