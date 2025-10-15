from unittest.mock import Mock

import pytest
from requests.exceptions import Timeout

from app import (
    check_website,
    detailed_results,
    monitoring_results,
    monitor_lock,
)


class FakeTimer:
    def __init__(self):
        self.current = 0.0

    def time(self):
        return self.current

    def sleep(self, seconds):
        self.current += seconds


def test_monitor_requires_url(client):
    response = client.post('/monitor', data={'duration': '5', 'frequency': '100'})
    assert response.status_code == 400
    assert response.get_json()['error'] == 'URL is required'


def test_monitor_validates_duration(client):
    response = client.post('/monitor', data={'url': 'example.com', 'duration': '0', 'frequency': '100'})
    assert response.status_code == 400
    assert 'Duration must be between' in response.get_json()['error']

    response = client.post('/monitor', data={'url': 'example.com', 'duration': '61', 'frequency': '100'})
    assert response.status_code == 400


def test_monitor_validates_frequency(client):
    response = client.post('/monitor', data={'url': 'example.com', 'duration': '5', 'frequency': '5'})
    assert response.status_code == 400
    assert 'Frequency must be between' in response.get_json()['error']

    response = client.post('/monitor', data={'url': 'example.com', 'duration': '5', 'frequency': '20000'})
    assert response.status_code == 400


def test_monitor_blocks_ssrf_targets(client):
    response = client.post('/monitor', data={'url': '127.0.0.1', 'duration': '1', 'frequency': '100'})
    assert response.status_code == 400
    assert response.get_json()['error'] == 'URL points to a disallowed host'

    response = client.post('/monitor', data={'url': 'localhost', 'duration': '1', 'frequency': '100'})
    assert response.status_code == 400


def test_monitor_prevents_concurrent_runs(client, monkeypatch):
    class DummyThread:
        def __init__(self, target, args=(), kwargs=None, daemon=None):
            self.target = target
            self.args = args
            self.kwargs = kwargs or {}

        def start(self):
            # Do not execute the worker so the URL stays marked as active
            pass

    monkeypatch.setattr('app.threading.Thread', DummyThread)

    first = client.post('/monitor', data={'url': 'example.com', 'duration': '1', 'frequency': '100'})
    assert first.status_code == 200

    second = client.post('/monitor', data={'url': 'example.com', 'duration': '1', 'frequency': '100'})
    assert second.status_code == 409
    assert second.get_json()['error'] == 'Monitoring for this URL is already in progress'


def test_monitor_successful_run_stores_results(client, monkeypatch):
    fake_result = {
        'url': 'http://example.com',
        'uptime': 100.0,
        'total_checks': 1,
        'successful_checks': 1,
        'duration': 1,
        'frequency': 100,
        'timestamp': '2024-01-01 00:00:00',
    }
    fake_checks = [{'timestamp': '00:00:00', 'success': True}]

    def fake_check(url, duration, frequency):
        assert url == 'http://example.com'
        return fake_result, fake_checks

    class ImmediateThread:
        def __init__(self, target, args=(), kwargs=None, daemon=None):
            self.target = target
            self.args = args
            self.kwargs = kwargs or {}

        def start(self):
            self.target(*self.args, **self.kwargs)

    monkeypatch.setattr('app.check_website', fake_check)
    monkeypatch.setattr('app.threading.Thread', ImmediateThread)

    response = client.post('/monitor', data={'url': 'example.com', 'duration': '1', 'frequency': '100'})
    assert response.status_code == 200

    results_response = client.get('/results', query_string={'url': 'example.com'})
    assert results_response.status_code == 200
    assert results_response.get_json() == fake_result

    detailed_response = client.get('/detailed_results', query_string={'url': 'example.com'})
    assert detailed_response.status_code == 200
    assert detailed_response.get_json() == fake_checks


def test_check_website_handles_timeout(monkeypatch):
    fake_timer = FakeTimer()
    responses = [
        Mock(status_code=200),
        Mock(status_code=200),
        Timeout(),
    ]

    def fake_get(url, timeout):
        assert url == 'http://example.com'
        assert timeout == 0.1
        result = responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr('app.requests.get', fake_get)

    result, check_results = check_website(
        'http://example.com',
        duration=0.005,
        frequency=100,
        time_func=fake_timer.time,
        sleep_func=fake_timer.sleep,
    )

    assert result['successful_checks'] == 2
    assert result['total_checks'] == 3
    assert result['uptime'] == pytest.approx((2 / 3) * 100)
    assert len(check_results) == 3
    assert check_results[-1]['success'] is False

    # Ensure results are not persisted automatically
    with monitor_lock:
        assert 'http://example.com' not in monitoring_results
        assert 'http://example.com' not in detailed_results
