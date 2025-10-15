from flask import Flask, render_template, request, jsonify
import requests
import time
from datetime import datetime
import threading
import uuid
import copy

app = Flask(__name__)


class MonitoringResultsManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._results = {}
        self._detailed_results = {}
        self._jobs_by_url = {}
        self._threads = {}
        self._job_urls = {}

    def create_job(self, url):
        job_id = str(uuid.uuid4())
        with self._lock:
            self._job_urls[job_id] = url
        return job_id

    def register_thread(self, job_id, thread):
        with self._lock:
            self._threads[job_id] = thread

    def complete_job(self, job_id, result, detailed_checks):
        result_with_id = dict(result)
        result_with_id['job_id'] = job_id

        with self._lock:
            self._results[job_id] = result_with_id
            self._detailed_results[job_id] = list(detailed_checks)

            url = result_with_id['url']
            self._jobs_by_url.setdefault(url, [])
            self._jobs_by_url[url].append(job_id)

            self._threads.pop(job_id, None)
            self._job_urls.pop(job_id, None)

    def get_result(self, job_id):
        with self._lock:
            result = self._results.get(job_id)
        return copy.deepcopy(result) if result is not None else None

    def get_detailed_result(self, job_id):
        with self._lock:
            detailed = self._detailed_results.get(job_id)
        return copy.deepcopy(detailed) if detailed is not None else None

    def get_latest_result_for_url(self, url):
        with self._lock:
            job_ids = self._jobs_by_url.get(url, [])
            if not job_ids:
                return None
            latest_job_id = job_ids[-1]
            result = self._results.get(latest_job_id)
        return copy.deepcopy(result) if result is not None else None

    def get_latest_detailed_result_for_url(self, url):
        with self._lock:
            job_ids = self._jobs_by_url.get(url, [])
            if not job_ids:
                return None
            latest_job_id = job_ids[-1]
            detailed = self._detailed_results.get(latest_job_id)
        return copy.deepcopy(detailed) if detailed is not None else None

    def get_all_results(self):
        with self._lock:
            results = copy.deepcopy(self._results)
        return results

    def get_all_detailed_results(self):
        with self._lock:
            detailed = copy.deepcopy(self._detailed_results)
        return detailed

    def reset(self):
        with self._lock:
            self._results.clear()
            self._detailed_results.clear()
            self._jobs_by_url.clear()
            self._threads.clear()
            self._job_urls.clear()

    def wait_for_completion(self, job_id, timeout=None):
        thread = None
        with self._lock:
            thread = self._threads.get(job_id)
        if thread is not None:
            thread.join(timeout)

    def wait_for_all(self, timeout=None):
        with self._lock:
            threads = list(self._threads.values())
        for thread in threads:
            thread.join(timeout)


results_manager = MonitoringResultsManager()


def monitoring_worker(job_id, url, duration, frequency, request_func=requests.get, sleep_func=time.sleep, time_func=time.time):
    """Monitor website for specified duration and calculate uptime."""
    start_time = time_func()
    end_time = start_time + (duration * 60)
    successful_checks = 0
    total_checks = 0
    check_results = []

    while time_func() < end_time:
        check_time = time_func()
        try:
            response = request_func(url, timeout=0.1)
            is_success = response.status_code == 200
        except Exception:
            is_success = False

        if is_success:
            successful_checks += 1
        total_checks += 1

        check_results.append({
            'timestamp': datetime.fromtimestamp(check_time).strftime('%H:%M:%S'),
            'success': is_success
        })

        sleep_func(frequency / 1000)

    uptime_percentage = (successful_checks / total_checks) * 100 if total_checks > 0 else 0
    result = {
        'url': url,
        'uptime': uptime_percentage,
        'total_checks': total_checks,
        'successful_checks': successful_checks,
        'duration': duration,
        'frequency': frequency,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    results_manager.complete_job(job_id, result, check_results)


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

    if not url.startswith(('http://', 'https://')):
        url = 'http://' + url

    job_id = results_manager.create_job(url)

    thread = threading.Thread(
        target=monitoring_worker,
        args=(job_id, url, duration, frequency),
        daemon=True
    )
    results_manager.register_thread(job_id, thread)
    thread.start()

    return jsonify({
        'message': 'Monitoring started',
        'url': url,
        'duration': duration,
        'frequency': frequency,
        'job_id': job_id
    })


@app.route('/results')
def get_results():
    job_id = request.args.get('job_id')
    url = request.args.get('url')

    if job_id:
        result = results_manager.get_result(job_id)
        return jsonify(result or {})

    if url:
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        result = results_manager.get_latest_result_for_url(url)
        return jsonify(result or {})

    return jsonify(results_manager.get_all_results())


@app.route('/detailed_results')
def get_detailed_results():
    job_id = request.args.get('job_id')
    url = request.args.get('url')

    if job_id:
        detailed = results_manager.get_detailed_result(job_id)
        return jsonify(detailed or [])

    if url:
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        detailed = results_manager.get_latest_detailed_result_for_url(url)
        return jsonify(detailed or [])

    return jsonify(results_manager.get_all_detailed_results())


if __name__ == '__main__':
    app.run(debug=True)
