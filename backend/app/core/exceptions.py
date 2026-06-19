from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from app.core.logging import get_logger

logger = get_logger("exceptions")


class DocumentPortalException(Exception):
    def __init__(self, message: str, original_error: Exception | None = None):
        self.message = message
        self.original_error = original_error
        super().__init__(self._build_message())

    def _build_message(self) -> str:
        if self.original_error is None:
            return self.message
        return f"{self.message}: {self.original_error}"


# --- Exception Handlers ---


async def custom_exception_handler(request: Request, exc: DocumentPortalException):
    logger.error(f"Business Logic Exception: {str(exc)}", exc_info=True)
    return JSONResponse(status_code=400, content={"detail": str(exc)})


async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"General Exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


# --- Setup Exception Handlers ---


def setup_exception_handlers(app: FastAPI):
    app.add_exception_handler(DocumentPortalException, custom_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
