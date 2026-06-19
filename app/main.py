from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.exceptions import setup_exception_handlers
from app.api.routes.auth import include_auth_routers  # noqa: E402
from app.api.routes.chat import router as chat_router  # noqa: E402
from app.api.routes.health import router as health_router  # noqa: E402
from app.api.routes.pages import router as pages_router  # noqa: E402
from app.api.routes.upload import router as upload_router  # noqa: E402
from app.api.routes.sessions import router as sessions_router  # noqa: E402

app = FastAPI(title="Multi-Document Chat API", version="1.0.0")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(health_router)
app.include_router(upload_router)
app.include_router(chat_router)
app.include_router(pages_router)
app.include_router(sessions_router)
include_auth_routers(app)
setup_exception_handlers(app)
