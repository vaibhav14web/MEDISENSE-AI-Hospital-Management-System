"""
backend/app/auth/password.py
Bcrypt hashing and verification functions using native bcrypt C-extension.
"""
import bcrypt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify plain text password against bcrypt hash.
    Safe against timing attacks and formatting errors.
    """
    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def hash_password(plain_password: str) -> str:
    """
    Generate secure bcrypt password hash with salt factor 12.
    """
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")

