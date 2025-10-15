from flask import Flask, render_template, request, jsonify
import os
import requests
import time
from datetime import datetime
import threading
import queue
from typing import Optional

from results_manager import MonitoringResultsManager

app = Flask(__name__)

# Retention configuration keeps monitoring history bounded in memory.
DEFAULT_HISTORY_LIMIT = 25
DEFAULT_PRUNE_ON_ACCESS = True


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_optional_int_env(name: str) -> Optional[int]:
    value = os.getenv(name)
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


history_limit = _get_int_env("MONITOR_HISTORY_LIMIT", DEFAULT_HISTORY_LIMIT)
ttl_seconds = _get_optional_int_env("MONITOR_HISTORY_TTL_SECONDS")
prune_on_access = _get_bool_env("MONITOR_PRUNE_ON_ACCESS", DEFAULT_PRUNE_ON_ACCESS)

results_manager = MonitoringResultsManager(
    history_limit=history_limit,
    ttl_seconds=ttl_seconds,
    prune_on_access=prune_on_access,
)


def normalize_url(url: str) -> str:
    if not url:
        return url
    if not url.startswith(("http://", "https://")):
        return "http://" + url
    return url


def check_website(url, duration, frequency, result_queue):
    """Monitor website for specified duration and calculate uptime"""
    start_time = time.time()
    end_time = start_time + (duration * 60)  # Convert minutes to seconds
    successful_checks = 0
    total_checks = 0
    check_results = []  # Store individual check results

    while time.time() < end_time:
        check_time = time.time()
        try:
            response = requests.get(url, timeout=0.1)  # 100ms timeout
            is_success = response.status_code == 200
            if is_success:
                successful_checks += 1
            total_checks += 1
        except Exception:
            is_success = False
            total_checks += 1

        # Store check result with timestamp
        check_results.append({
            'timestamp': datetime.fromtimestamp(check_time).strftime('%H:%M:%S'),
            'success': is_success
        })

        time.sleep(frequency / 1000)  # Convert milliseconds to seconds

    uptime_percentage = (successful_checks / total_checks) * 100 if total_checks > 0 else 0
    timestamp = datetime.utcnow().isoformat(timespec='seconds') + 'Z'
    result = {
        'url': url,
        'uptime': uptime_percentage,
        'total_checks': total_checks,
        'successful_checks': successful_checks,
        'duration': duration,
        'frequency': frequency,
        'timestamp': timestamp
    }

    # Store the results with bounded retention
    results_manager.store_run(url, result, check_results)
    result_queue.put(result)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/monitor', methods=['POST'])
def monitor():
    url = request.form.get('url')
    duration = request.form.get('duration', type=int)
    frequency = request.form.get('frequency', type=int)

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    if not duration or duration < 1 or duration > 60:
        return jsonify({'error': 'Duration must be between 1 and 60 minutes'}), 400

    if not frequency or frequency < 10 or frequency > 10000:
        return jsonify({'error': 'Frequency must be between 10 and 10000 milliseconds'}), 400

    # Add http:// if not present
    url = normalize_url(url)

    # Create a queue for the monitoring result
    result_queue = queue.Queue()

    # Start monitoring in a separate thread
    thread = threading.Thread(target=check_website, args=(url, duration, frequency, result_queue))
    thread.start()

    return jsonify({'message': 'Monitoring started', 'url': url, 'duration': duration, 'frequency': frequency})


@app.route('/results')
def get_results():
    url = request.args.get('url')
    if url:
        url = normalize_url(url)
        return jsonify(results_manager.get_latest_summary(url))
    return jsonify(results_manager.get_all_summaries())


@app.route('/detailed_results')
def get_detailed_results():
    url = request.args.get('url')
    if url:
        url = normalize_url(url)
        return jsonify(results_manager.get_latest_checks(url))
    return jsonify(results_manager.get_all_checks())


if __name__ == '__main__':
    app.run(debug=True)
