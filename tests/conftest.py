import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quran_lingo import app as app_module
from quran_lingo.progress import ProfileStore


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture(scope="session")
def shared_app(tmp_path_factory):
    instance = app_module.App(tmp_path_factory.mktemp("session") / "progress.db")
    yield instance
    instance.root.destroy()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def app(shared_app, tmp_path, clock):
    shared_app.stop_timer()
    shared_app.store.close()
    shared_app.store = ProfileStore(tmp_path / "progress.db")
    shared_app.clock = clock
    shared_app.session = None
    profile_id = shared_app.store.create_profile("Tester")
    shared_app.select_profile(profile_id, "Tester")
    shared_app.root.update()
    yield shared_app
    shared_app.stop_timer()
