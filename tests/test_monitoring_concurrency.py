import itertools
import threading
import time

import pytest

import app


@pytest.fixture(autouse=True)
def reset_results_manager():
    app.results_manager.reset()
    yield
    app.results_manager.wait_for_all()
    app.results_manager.reset()


def test_results_manager_thread_safety():
    num_jobs = 20
    recorded_results = {}
    lock = threading.Lock()

    def worker(index):
        url = f"http://example.com/{index % 2}"
        job_id = app.results_manager.create_job(url)
        summary = {
            'url': url,
            'uptime': 100.0,
            'total_checks': index + 1,
            'successful_checks': index + 1,
            'duration': 1,
            'frequency': 100,
            'timestamp': f"2024-01-01 00:00:{index:02d}"
        }
        expected_summary = dict(summary, job_id=job_id)
        details = [{'timestamp': f"00:00:{index:02d}", 'success': True}]

        app.results_manager.complete_job(job_id, summary, details)

        with lock:
            recorded_results[job_id] = (expected_summary, details)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(num_jobs)]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    stored_results = app.results_manager.get_all_results()
    assert len(stored_results) == num_jobs

    for job_id, (expected_summary, expected_details) in recorded_results.items():
        assert stored_results[job_id] == expected_summary
        assert app.results_manager.get_detailed_result(job_id) == expected_details

    urls = {summary['url'] for summary, _ in recorded_results.values()}
    for url in urls:
        latest = app.results_manager.get_latest_result_for_url(url)
        assert latest is not None
        assert latest['url'] == url
        assert latest['job_id'] in {
            job_id for job_id, (summary, _) in recorded_results.items() if summary['url'] == url
        }


def test_monitor_endpoint_handles_concurrent_requests(monkeypatch):
    counter = itertools.count()

    def instant_worker(job_id, url, duration, frequency):
        order = next(counter)
        summary = {
            'url': url,
            'uptime': 100.0,
            'total_checks': order + 1,
            'successful_checks': order + 1,
            'duration': duration,
            'frequency': frequency,
            'timestamp': f"2024-01-01 00:00:{order:02d}"
        }
        details = [{'timestamp': f"00:00:{order:02d}", 'success': True}]
        app.results_manager.complete_job(job_id, summary, details)

    monkeypatch.setattr(app, 'monitoring_worker', instant_worker)

    client = app.app.test_client()

    response_one = client.post('/monitor', data={'url': 'example.com', 'duration': 1, 'frequency': 100})
    response_two = client.post('/monitor', data={'url': 'example.com', 'duration': 1, 'frequency': 100})

    assert response_one.status_code == 200
    assert response_two.status_code == 200

    data_one = response_one.get_json()
    data_two = response_two.get_json()

    assert data_one['job_id'] != data_two['job_id']

    def wait_for_result(job_id, timeout=1.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            payload = client.get(f'/results?job_id={job_id}').get_json()
            if payload and payload.get('uptime') is not None:
                return payload
            time.sleep(0.01)
        raise AssertionError('Timed out waiting for monitoring result')

    result_one = wait_for_result(data_one['job_id'])
    result_two = wait_for_result(data_two['job_id'])

    assert result_one['job_id'] == data_one['job_id']
    assert result_two['job_id'] == data_two['job_id']
    assert result_one['url'] == 'http://example.com'
    assert result_two['url'] == 'http://example.com'
    assert result_one['total_checks'] != result_two['total_checks']

    detailed_one = client.get(f"/detailed_results?job_id={data_one['job_id']}").get_json()
    detailed_two = client.get(f"/detailed_results?job_id={data_two['job_id']}").get_json()

    assert isinstance(detailed_one, list) and detailed_one
    assert isinstance(detailed_two, list) and detailed_two

    latest_by_url = client.get('/results?url=example.com').get_json()
    assert latest_by_url['url'] == 'http://example.com'
    assert latest_by_url['job_id'] in {data_one['job_id'], data_two['job_id']}

    all_results = client.get('/results').get_json()
    assert data_one['job_id'] in all_results
    assert data_two['job_id'] in all_results
