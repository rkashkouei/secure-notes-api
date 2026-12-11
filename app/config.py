"""App settings, read from environment variables.

Values are read when the function is called (not at import time), so tests
and Docker can change them with environment variables.
"""

import os

# The secret comes from the challenge PDF. It is only a fallback so the
# project runs with zero setup.
# TODO: in production, require JWT_SECRET from the environment / a secret
# manager and fail at startup if it is missing. Never commit real secrets.
DEFAULT_JWT_SECRET = "tech-interview-secret-2026"
JWT_ALGORITHM = "HS256"


def get_jwt_secret() -> str:
    return os.getenv("JWT_SECRET", DEFAULT_JWT_SECRET)


def get_db_path() -> str:
    return os.getenv("DB_PATH", "notes.db")
