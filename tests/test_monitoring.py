import queue

import pytest
import requests

import app

TEST_DURATION_MINUTES = 0.001
TEST_FREQUENCY_MS = 100


@pytest.fixture(autouse=True)
def reset_state():
    app.monitoring_results.clear()
    app.detailed_results.clear()
    app.app.config['REQUEST_TIMEOUT'] = app.DEFAULT_REQUEST_TIMEOUT
    yield
    app.monitoring_results.clear()
    app.detailed_results.clear()
    app.app.config['REQUEST_TIMEOUT'] = app.DEFAULT_REQUEST_TIMEOUT


@pytest.fixture
def single_iteration_clock(monkeypatch):
    def time_sequence():
        values = [0, 0.01, 0.02, 0.07]
        for value in values:
            yield value
        while True:
            yield values[-1]

    iterator = time_sequence()
    monkeypatch.setattr(app.time, 'time', lambda: next(iterator))
    monkeypatch.setattr(app.time, 'sleep', lambda _: None)


def test_check_website_records_timeout_error(single_iteration_clock):
    class TimeoutSession:
        def get(self, *args, **kwargs):
            raise requests.Timeout("Connection timed out")

    url = 'http://example.com'
    result_queue = queue.Queue()

    app.check_website(
        url,
        duration=TEST_DURATION_MINUTES,
        frequency=TEST_FREQUENCY_MS,
        result_queue=result_queue,
        session=TimeoutSession()
    )

    result = result_queue.get(timeout=1)

    assert result['total_checks'] == 1
    assert result['successful_checks'] == 0
    assert result['errors']
    last_error = result['errors'][-1]
    assert last_error['type'] == 'Timeout'
    assert 'timestamp' in last_error

    assert app.monitoring_results[url]['last_error'] == last_error
    detailed = app.detailed_results[url][0]
    assert detailed['success'] is False
    assert detailed['error']['type'] == 'Timeout'


def test_check_website_records_non_200_response(single_iteration_clock):
    class Response:
        def __init__(self, status_code):
            self.status_code = status_code
            self.ok = status_code == 200

    class Non200Session:
        def __init__(self):
            self.calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            return Response(503)

    session = Non200Session()
    url = 'http://example.com'
    result_queue = queue.Queue()

    app.check_website(
        url,
        duration=TEST_DURATION_MINUTES,
        frequency=TEST_FREQUENCY_MS,
        result_queue=result_queue,
        session=session
    )

    result = result_queue.get(timeout=1)

    assert session.calls == 1
    assert result['total_checks'] == 1
    assert result['successful_checks'] == 0
    assert result['errors']
    error = result['errors'][0]
    assert error['type'] == 'http_error'
    assert error['status_code'] == 503

    detailed = app.detailed_results[url][0]
    assert detailed['status_code'] == 503
    assert detailed['error']['status_code'] == 503


def test_check_website_uses_configured_timeout(single_iteration_clock, monkeypatch):
    class Response:
        def __init__(self, status_code):
            self.status_code = status_code
            self.ok = status_code == 200

    class RecordingSession:
        def __init__(self):
            self.timeouts = []

        def get(self, url, timeout):
            self.timeouts.append(timeout)
            return Response(200)

    session = RecordingSession()
    monkeypatch.setitem(app.app.config, 'REQUEST_TIMEOUT', (4.0, 6.0))

    url = 'http://example.com'
    result_queue = queue.Queue()

    app.check_website(
        url,
        duration=TEST_DURATION_MINUTES,
        frequency=TEST_FREQUENCY_MS,
        result_queue=result_queue,
        session=session
    )

    result = result_queue.get(timeout=1)

    assert session.timeouts == [(4.0, 6.0)]
    assert result['successful_checks'] == 1
    assert result['errors'] == []
    assert result['last_error'] is None
