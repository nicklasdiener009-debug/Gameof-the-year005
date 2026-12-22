import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "netsim")]


@pytest.fixture(scope="session")
def content():
    return os.environ.get("CONTENT", str(HERE.parent.parent / "content" / "data"))


@pytest.fixture(scope="session")
def data(content):
    from standin import tables
    return tables(content)


def pytest_addoption(parser):
    parser.addoption("--slow", action="store_true", help="also play the whole first stage")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--slow"):
        for i in items:
            if "slow" in i.keywords:
                i.add_marker(pytest.mark.skip(reason="needs --slow"))


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: takes more than ten seconds")
