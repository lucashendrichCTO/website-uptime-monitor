from flask import Flask, render_template, request, jsonify
import requests
from requests.exceptions import RequestException
import time
from datetime import datetime
import threading
from urllib.parse import urlparse
import ipaddress

app = Flask(__name__)

# Store monitoring results
monitoring_results = {}
detailed_results = {}
monitor_lock = threading.Lock()
active_monitors = set()

REQUEST_TIMEOUT = 0.1
ALLOWED_SCHEMES = ("http", "https")


def normalize_url(url):
    """Normalize URLs to ensure they include a scheme."""
    if url is None:
        return None, None

    url = url.strip()
    parsed = urlparse(url)
    if not parsed.scheme:
        url = f"http://{url}"
        parsed = urlparse(url)
    return url, parsed


def is_disallowed_host(hostname):
    """Block local, private, and loopback hosts to mitigate SSRF."""
    if not hostname:
        return True

    hostname = hostname.lower()
    if hostname == "localhost" or hostname.endswith(".localhost"):
        return True

    if hostname.startswith("127."):
        return True

    if hostname == "::1":
        return True

    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        # Not an IP literal
        return False

    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
    )


def check_website(url, duration, frequency, time_func=None, sleep_func=None):
    """Monitor website for specified duration and calculate uptime."""
    time_func = time_func or time.time
    sleep_func = sleep_func or time.sleep

    start_time = time_func()
    end_time = start_time + (duration * 60)
    successful_checks = 0
    total_checks = 0
    check_results = []

    while time_func() < end_time:
        check_time = time_func()
        try:
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
            is_success = response.status_code == 200
        except RequestException:
            is_success = False

        total_checks += 1
        if is_success:
            successful_checks += 1

        check_results.append({
            "timestamp": datetime.fromtimestamp(check_time).strftime("%H:%M:%S"),
            "success": is_success,
        })

        sleep_func(frequency / 1000)

    uptime_percentage = (successful_checks / total_checks) * 100 if total_checks else 0
    result = {
        "url": url,
        "uptime": uptime_percentage,
        "total_checks": total_checks,
        "successful_checks": successful_checks,
        "duration": duration,
        "frequency": frequency,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return result, check_results


def monitoring_worker(url, duration, frequency):
    """Background worker that performs monitoring and stores results."""
    result = None
    check_results = []

    try:
        result, check_results = check_website(url, duration, frequency)
    finally:
        with monitor_lock:
            if result is not None:
                monitoring_results[url] = result
                detailed_results[url] = check_results
            active_monitors.discard(url)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/monitor', methods=['POST'])
def monitor():
    raw_url = request.form.get('url', '').strip()
    duration = request.form.get('duration', type=int)
    frequency = request.form.get('frequency', type=int)

    if not raw_url:
        return jsonify({'error': 'URL is required'}), 400

    normalized_url, parsed_url = normalize_url(raw_url)

    if not parsed_url or parsed_url.scheme not in ALLOWED_SCHEMES:
        return jsonify({'error': 'Only HTTP and HTTPS URLs are supported'}), 400

    if is_disallowed_host(parsed_url.hostname):
        return jsonify({'error': 'URL points to a disallowed host'}), 400

    if not duration or duration < 1 or duration > 60:
        return jsonify({'error': 'Duration must be between 1 and 60 minutes'}), 400

    if not frequency or frequency < 10 or frequency > 10000:
        return jsonify({'error': 'Frequency must be between 10 and 10000 milliseconds'}), 400

    with monitor_lock:
        if normalized_url in active_monitors:
            return jsonify({'error': 'Monitoring for this URL is already in progress'}), 409
        active_monitors.add(normalized_url)

    thread = threading.Thread(
        target=monitoring_worker,
        args=(normalized_url, duration, frequency),
        daemon=True
    )
    thread.start()

    return jsonify({'message': 'Monitoring started', 'url': normalized_url, 'duration': duration, 'frequency': frequency})


@app.route('/results')
def get_results():
    url = request.args.get('url')
    with monitor_lock:
        if url:
            normalized_url, parsed_url = normalize_url(url)
            if not parsed_url or parsed_url.scheme not in ALLOWED_SCHEMES:
                return jsonify({})
            return jsonify(monitoring_results.get(normalized_url, {}))
        return jsonify(dict(monitoring_results))


@app.route('/detailed_results')
def get_detailed_results():
    url = request.args.get('url')
    with monitor_lock:
        if url:
            normalized_url, parsed_url = normalize_url(url)
            if not parsed_url or parsed_url.scheme not in ALLOWED_SCHEMES:
                return jsonify([])
            return jsonify(detailed_results.get(normalized_url, []))
        return jsonify({key: value for key, value in detailed_results.items()})


if __name__ == '__main__':
    app.run(debug=True)
