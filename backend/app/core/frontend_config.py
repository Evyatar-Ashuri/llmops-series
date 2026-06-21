import os

DEFAULT_FRONTEND_URL = "http://localhost:5173"
DEFAULT_BACKEND_URL = "http://localhost:8000"


def _normalize_base_url(url: str) -> str:
    return url.rstrip("/")


FRONTEND_URL = _normalize_base_url(os.getenv("FRONTEND_URL", DEFAULT_FRONTEND_URL))
BACKEND_URL = _normalize_base_url(os.getenv("BACKEND_URL", DEFAULT_BACKEND_URL))


def frontend_url(path: str = "") -> str:
    """Build an absolute URL on the React SPA origin (post-login / logout redirects)."""
    if not path:
        return FRONTEND_URL

    normalized_path = path if path.startswith("/") else f"/{path}"
    return f"{FRONTEND_URL}{normalized_path}"


def backend_url(path: str = "") -> str:
    """Build an absolute URL on the FastAPI backend origin."""
    if not path:
        return BACKEND_URL

    normalized_path = path if path.startswith("/") else f"/{path}"
    return f"{BACKEND_URL}{normalized_path}"


def google_oauth_redirect_uri() -> str:
    """
    OAuth redirect URI registered with Google.

    Always targets the FastAPI backend — Google redirects here with the auth
    code; the backend exchanges the code, sets the HttpOnly cookie, then
    redirects the browser to FRONTEND_URL.
    """
    configured = os.getenv("GOOGLE_OAUTH_REDIRECT_URI")
    if configured:
        return configured

    return backend_url("/auth/google/callback")
