"""Integration test configuration — requires a real Mudra Link device."""
import pytest


def pytest_collection_modifyitems(config, items):
    """Skip integration tests unless --device flag is passed."""
    if not config.getoption("--device", default=False):
        skip = pytest.mark.skip(reason="needs --device flag and real hardware")
        for item in items:
            if "integration" in str(item.fspath):
                item.add_marker(skip)


def pytest_addoption(parser):
    parser.addoption("--device", action="store_true", default=False,
                     help="Run integration tests with real Mudra Link device")
