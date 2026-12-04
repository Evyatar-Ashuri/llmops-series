import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi_users.exceptions import UserAlreadyExists
from fastapi_users.jwt import decode_jwt, generate_jwt
from fastapi_users.router.oauth import STATE_TOKEN_AUDIENCE

from app.auth.schemas import UserCreate, UserRead, UserUpdate
from app.auth.service import auth_backend, fastapi_users, google_oauth_client
from app.core.frontend_config import frontend_url, google_oauth_redirect_uri
from app.core.logging import get_logger
from app.auth.service import IS_PRODUCTION

logger = get_logger("auth")

router_prefix = "/auth"
router_tags = ["auth"]

OAUTH_STATE_SECRET = os.getenv("OAUTH_STATE_SECRET")
if not OAUTH_STATE_SECRET:
    raise ValueError("OAUTH_STATE_SECRET is not set")

ENABLE_LOCAL_AUTH = (
    os.getenv("ENABLE_LOCAL_AUTH", "false").lower() == "true"
)


def include_auth_routers(app: FastAPI) -> None:

    if ENABLE_LOCAL_AUTH:
        app.include_router(
            fastapi_users.get_auth_router(auth_backend),
            prefix=f"{router_prefix}/jwt",
            tags=router_tags,
        )

        app.include_router(
            fastapi_users.get_register_router(UserRead, UserCreate),
            prefix=router_prefix,
            tags=router_tags,
        )

        app.include_router(
            fastapi_users.get_users_router(UserRead, UserUpdate),
            prefix="/users",
            tags=["users"],
        )

    auth_router = APIRouter(
        prefix=f"{router_prefix}/google",
        tags=router_tags,
    )

    @auth_router.get("/authorize")
    async def google_authorize():
        logger.info("Google OAuth authorization flow initiated")
        state_data = {
            "aud": STATE_TOKEN_AUDIENCE,
            "exp": int(
                (datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp()
            ),
        }

        state = generate_jwt(state_data, OAUTH_STATE_SECRET)

        redirect_uri = google_oauth_redirect_uri()
        authorization_url = await google_oauth_client.get_authorization_url(
            redirect_uri,
            state=state,
            scope=["openid", "email", "profile"],
        )

        return RedirectResponse(
            url=authorization_url, status_code=status.HTTP_302_FOUND
        )

    @auth_router.get("/callback")
    async def google_callback(
        request: Request,
        code: str,
        state: str,
        user_manager=Depends(fastapi_users.get_user_manager),
        strategy=Depends(auth_backend.get_strategy),
    ):
        try:
            decode_jwt(state, OAUTH_STATE_SECRET, [STATE_TOKEN_AUDIENCE])
        except Exception:
            logger.warning("Invalid OAuth state received during Google callback")
            raise HTTPException(status_code=400, detail="Invalid OAuth state")

        try:
            token = await google_oauth_client.get_access_token(
                code,
                google_oauth_redirect_uri(),
            )
        except Exception as exc:
            logger.error(f"Failed to exchange code for token: {str(exc)}")
            raise HTTPException(
                status_code=400, detail="Failed to authenticate with Google"
            )

        try:
            account_id, account_email = await google_oauth_client.get_id_email(
                token["access_token"]
            )
        except Exception as exc:
            logger.error(f"Failed to fetch user info from Google: {type(exc).__name__}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to fetch user info from Google: {type(exc).__name__}",
            )

        try:
            user = await user_manager.oauth_callback(
                google_oauth_client.name,
                token["access_token"],
                account_id,
                account_email,
                token.get("expires_at"),
                token.get("refresh_token"),
                request,
                associate_by_email=False,
                is_verified_by_default=True,
            )
            logger.info(
                f"Successfully processed Google OAuth for user: {account_email}"
            )
        except UserAlreadyExists:
            logger.warning(
                f"OAuth user already exists but sync failed: {account_email}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OAuth user already exists",
            )
        except Exception as exc:
            logger.error(f"Error during user oauth_callback: {str(exc)}")
            raise HTTPException(
                status_code=500, detail="Internal server error during authentication"
            )

        login_response = await auth_backend.login(strategy, user)
        await user_manager.on_after_login(user, request)

        logger.info(f"User {account_email} logged in successfully via Google")

        redirect_response = RedirectResponse(
            url=frontend_url("/chat"),
            status_code=status.HTTP_302_FOUND,
        )

        for key, value in login_response.headers.items():
            if key.lower() == "set-cookie":
                redirect_response.headers.append("set-cookie", value)

        return redirect_response

    @auth_router.get("/logout")
    async def logout():
        logger.info("User logout initiated")

        response = RedirectResponse(
            url=frontend_url("/login"),
            status_code=status.HTTP_302_FOUND,
        )

        response.delete_cookie(
            key="rag_auth",
            path="/",
            httponly=True,
            samesite="lax",
            secure=IS_PRODUCTION,
        )

        return response

    @auth_router.get("/me", response_model=UserRead)
    async def me(user=Depends(fastapi_users.current_user(active=True))):
        return user

    app.include_router(auth_router)
