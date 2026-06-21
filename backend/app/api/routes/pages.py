"""
Legacy Jinja2 page routes (deprecated).

These routes serve the original server-rendered UI at the backend origin.
The React SPA at FRONTEND_URL is the primary user interface.

Deprecated routes (scheduled for removal — see docs/spa-migration.md):
  GET /        → use FRONTEND_URL/chat
  GET /login   → use FRONTEND_URL/login
  GET /portal  → use FRONTEND_URL/chat
"""

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from app.auth.database import User
from app.auth.service import fastapi_users
from app.core.templates import templates

router = APIRouter(tags=["pages"])

current_optional_user = fastapi_users.current_user(optional=True)


@router.get("/", response_class=HTMLResponse, deprecated=True)
async def home_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    """Deprecated: legacy Jinja home. Primary UI: FRONTEND_URL/chat."""
    if not user or not user.is_active:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )


@router.get("/login", response_class=HTMLResponse, deprecated=True)
async def login_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    """Deprecated: legacy Jinja login. Primary UI: FRONTEND_URL/login."""
    if user and user.is_active:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={},
    )


@router.get("/portal", response_class=HTMLResponse, deprecated=True)
async def portal_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    """Deprecated: legacy Jinja portal alias. Primary UI: FRONTEND_URL/chat."""
    if not user or not user.is_active:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )
