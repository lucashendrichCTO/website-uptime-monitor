from __future__ import annotations

from pathlib import Path

from flask import Flask

from .config import Config
from .routes import bp as monitor_bp
from .services import MonitoringService
from .storage import ResultStore


PACKAGE_ROOT = Path(__file__).resolve().parent
TEMPLATE_FOLDER = PACKAGE_ROOT.parent / "templates"

DEFAULTS = {
    "DEBUG": Config.DEBUG,
    "REQUEST_TIMEOUT": 0.1,
    "RESULT_RETENTION_LIMIT": 0,
    "MIN_DURATION_MINUTES": 1,
    "MAX_DURATION_MINUTES": 60,
    "MIN_FREQUENCY_MS": 10,
    "MAX_FREQUENCY_MS": 10000,
}


def create_app(config_class: type[Config] | str | None = None) -> Flask:
    app = Flask(__name__, template_folder=str(TEMPLATE_FOLDER))

    if config_class is None:
        config_class = Config

    if isinstance(config_class, dict):
        app.config.from_mapping(config_class)
    else:
        app.config.from_object(config_class)

    for key, value in DEFAULTS.items():
        app.config.setdefault(key, value)

    store = ResultStore(app.config.get("RESULT_RETENTION_LIMIT"))
    service = MonitoringService(store, app.config["REQUEST_TIMEOUT"])

    app.extensions["result_store"] = store
    app.extensions["monitoring_service"] = service

    app.register_blueprint(monitor_bp)

    return app


__all__ = ["create_app"]
