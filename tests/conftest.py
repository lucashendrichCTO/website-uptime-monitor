import pytest

from app import app, monitoring_results, detailed_results, active_monitors, monitor_lock


@pytest.fixture(autouse=True)
def reset_state():
    with monitor_lock:
        monitoring_results.clear()
        detailed_results.clear()
        active_monitors.clear()
    yield
    with monitor_lock:
        monitoring_results.clear()
        detailed_results.clear()
        active_monitors.clear()


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as testing_client:
        yield testing_client
