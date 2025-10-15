from __future__ import annotations

from flask import Blueprint, current_app, jsonify, render_template, request


bp = Blueprint("monitor", __name__)


def _normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return f"http://{url}"
    return url


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/monitor", methods=["POST"])
def monitor():
    url = (request.form.get("url") or "").strip()
    duration = request.form.get("duration", type=int)
    frequency = request.form.get("frequency", type=int)

    if not url:
        return jsonify({"error": "URL is required"}), 400

    config = current_app.config

    min_duration = config.get("MIN_DURATION_MINUTES", 1)
    max_duration = config.get("MAX_DURATION_MINUTES", 60)
    if duration is None or duration < min_duration or duration > max_duration:
        return (
            jsonify(
                {
                    "error": f"Duration must be between {min_duration} and {max_duration} minutes",
                }
            ),
            400,
        )

    min_frequency = config.get("MIN_FREQUENCY_MS", 10)
    max_frequency = config.get("MAX_FREQUENCY_MS", 10000)
    if frequency is None or frequency < min_frequency or frequency > max_frequency:
        return (
            jsonify(
                {
                    "error": f"Frequency must be between {min_frequency} and {max_frequency} milliseconds",
                }
            ),
            400,
        )

    normalized_url = _normalize_url(url)

    monitoring_service = current_app.extensions["monitoring_service"]
    monitoring_service.start_monitoring(normalized_url, duration, frequency)

    return jsonify(
        {
            "message": "Monitoring started",
            "url": normalized_url,
            "duration": duration,
            "frequency": frequency,
        }
    )


@bp.route("/results")
def get_results():
    url = request.args.get("url")
    result_store = current_app.extensions["result_store"]

    if url:
        normalized_url = _normalize_url(url)
        return jsonify(result_store.get_summary(normalized_url))

    return jsonify(result_store.get_summary())


@bp.route("/detailed_results")
def get_detailed_results():
    url = request.args.get("url")
    result_store = current_app.extensions["result_store"]

    if url:
        normalized_url = _normalize_url(url)
        return jsonify(result_store.get_details(normalized_url))

    return jsonify(result_store.get_details())
