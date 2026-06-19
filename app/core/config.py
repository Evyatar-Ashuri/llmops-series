from functools import lru_cache
from app.utils.config_loader import load_config


@lru_cache(maxsize=1)
def get_settings() -> dict:
    return load_config()
