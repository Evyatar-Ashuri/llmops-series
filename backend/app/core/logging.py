import logging
from rich.logging import RichHandler
from rich.traceback import install as install_rich_traceback


def get_logger(name: str) -> logging.Logger:
    install_rich_traceback(
        show_locals=False,
        suppress=["fastapi", "starlette", "uvicorn", "anyio"],
        width=100,  # narrower width that matches Docker
        extra_lines=0,  # don't show extra code lines around
        theme="monokai",  # monokai theme
    )

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    # 2. Compact handler
    rich_handler = RichHandler(
        rich_tracebacks=True,
        tracebacks_show_locals=False,
        tracebacks_suppress=["fastapi", "starlette", "uvicorn", "anyio"],
        tracebacks_extra_lines=0,  # prevent large code blocks
        markup=True,
        show_path=True,  # keep the path on the right (critical for debugging)
    )

    # clean format without extra additions
    formatter = logging.Formatter(fmt="%(message)s")
    rich_handler.setFormatter(formatter)

    logger.addHandler(rich_handler)
    logger.propagate = False

    return logger


GLOBAL_LOGGER = get_logger("app")
