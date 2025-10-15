from flask import Flask, render_template, request, jsonify
import requests
import time
from datetime import datetime
import threading
import queue

app = Flask(__name__)
DEFAULT_REQUEST_TIMEOUT = (3.0, 5.0)
app.config.setdefault('REQUEST_TIMEOUT', DEFAULT_REQUEST_TIMEOUT)

# Store monitoring results
monitoring_results = {}
detailed_results = {}  # Store detailed check results for charts

def check_website(url, duration, frequency, result_queue, session=None, request_timeout=None):
    """Monitor website for specified duration and calculate uptime."""
    logger = app.logger
    start_time = time.time()
    end_time = start_time + (duration * 60)  # Convert minutes to seconds
    successful_checks = 0
    total_checks = 0
    check_results = []  # Store individual check results
    errors = []

    session_provided = session is not None
    session = session or requests.Session()
    timeout = request_timeout if request_timeout is not None else app.config.get('REQUEST_TIMEOUT', DEFAULT_REQUEST_TIMEOUT)

    try:
        while time.time() < end_time:
            check_time = time.time()
            formatted_timestamp = datetime.fromtimestamp(check_time).strftime('%H:%M:%S')
            error_record = None
            status_code = None
            is_success = False

            try:
                response = session.get(url, timeout=timeout)
                status_code = response.status_code
                is_success = getattr(response, 'ok', response.status_code == 200)
                if is_success:
                    successful_checks += 1
                else:
                    error_record = {
                        'type': 'http_error',
                        'message': f'Received status code {status_code}',
                        'status_code': status_code,
                        'timestamp': formatted_timestamp
                    }
                    logger.warning(
                        "website_check_http_error",
                        extra={
                            "url": url,
                            "status_code": status_code,
                            "timestamp": formatted_timestamp
                        }
                    )
            except requests.RequestException as exc:
                error_record = {
                    'type': exc.__class__.__name__,
                    'message': str(exc),
                    'timestamp': formatted_timestamp
                }
                logger.error(
                    "website_check_exception",
                    exc_info=True,
                    extra={
                        "url": url,
                        "timestamp": formatted_timestamp
                    }
                )

            total_checks += 1

            if error_record:
                errors.append(error_record)

            check_results.append({
                'timestamp': formatted_timestamp,
                'success': is_success,
                'status_code': status_code,
                'error': error_record
            })

            time.sleep(frequency / 1000)  # Convert milliseconds to seconds
    finally:
        if not session_provided:
            session.close()

    uptime_percentage = (successful_checks / total_checks) * 100 if total_checks > 0 else 0
    result = {
        'url': url,
        'uptime': uptime_percentage,
        'total_checks': total_checks,
        'successful_checks': successful_checks,
        'duration': duration,
        'frequency': frequency,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'errors': errors,
        'last_error': errors[-1] if errors else None
    }

    # Store the results
    monitoring_results[url] = result
    detailed_results[url] = check_results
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
    if not url.startswith(('http://', 'https://')):
        url = 'http://' + url
    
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
        # Add http:// if not present
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        return jsonify(monitoring_results.get(url, {}))
    return jsonify(monitoring_results)

@app.route('/detailed_results')
def get_detailed_results():
    url = request.args.get('url')
    if url:
        # Add http:// if not present
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        return jsonify(detailed_results.get(url, []))
    return jsonify(detailed_results)

if __name__ == '__main__':
    app.run(debug=True) 