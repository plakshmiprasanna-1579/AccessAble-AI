"""Production-aware configuration for AccessAble AI."""

import os


class Config:
    APP_ENV = os.getenv("APP_ENV", "development").lower()

    SECRET_KEY = os.getenv("ACCESSABLE_SECRET_KEY")

    if APP_ENV == "production" and not SECRET_KEY:
        raise RuntimeError("ACCESSABLE_SECRET_KEY must be configured in production.")

    SECRET_KEY = SECRET_KEY or "local-demo-secret-change-before-deployment"

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = APP_ENV == "production"

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
