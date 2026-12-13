import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quran_lingo import app as app_module
from quran_lingo.progress import Progress


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture(scope="session")
def shared_app():
    instance = app_module.App()
    yield instance
    instance.root.destroy()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def app(shared_app, tmp_path, clock):
    shared_app.stop_timer()
    shared_app.progress.close()
    shared_app.progress = Progress(tmp_path / "progress.db")
    shared_app.clock = clock
    shared_app.round_exit = None
    shared_app.show_home()
    shared_app.root.update()
    yield shared_app
    shared_app.stop_timer()
