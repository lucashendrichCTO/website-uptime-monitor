import os
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


TRUE_VALUES = {"1", "true", "t", "yes", "y", "on"}
FALSE_VALUES = {"0", "false", "f", "no", "n", "off"}


def _get_bool(env_var: str, default: str = "false") -> bool:
    value = os.getenv(env_var)
    if value is None:
        value = default
    value = value.strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    return default.strip().lower() in TRUE_VALUES


def _get_float(env_var: str, default: float) -> float:
    value = os.getenv(env_var)
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _get_int(env_var: str, default: int) -> int:
    value = os.getenv(env_var)
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class Config:
    """Default application configuration loaded from the environment."""

    DEBUG: bool = _get_bool("FLASK_DEBUG", default=os.getenv("DEBUG", "false"))
    REQUEST_TIMEOUT: float = _get_float("REQUEST_TIMEOUT", 0.1)
    RESULT_RETENTION_LIMIT: Optional[int] = _get_int("RESULT_RETENTION_LIMIT", 0)
    MIN_DURATION_MINUTES: int = _get_int("MIN_DURATION_MINUTES", 1)
    MAX_DURATION_MINUTES: int = _get_int("MAX_DURATION_MINUTES", 60)
    MIN_FREQUENCY_MS: int = _get_int("MIN_FREQUENCY_MS", 10)
    MAX_FREQUENCY_MS: int = _get_int("MAX_FREQUENCY_MS", 10000)
