from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from app.auth.database import User
from app.auth.service import fastapi_users
from app.core.templates import templates

router = APIRouter(tags=["pages"])

current_optional_user = fastapi_users.current_user(optional=True)


@router.get("/", response_class=HTMLResponse)
async def home_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    if not user or not user.is_active:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    if user and user.is_active:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={},
    )


@router.get("/portal", response_class=HTMLResponse)
async def portal_page(
    request: Request,
    user: User | None = Depends(current_optional_user),
):
    if not user or not user.is_active:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )
