import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quran_lingo import app as app_module
from quran_lingo.core import actions


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture(scope="session")
def tk_clock():
    return FakeClock()


@pytest.fixture(scope="session")
def shared_app(tmp_path_factory, tk_clock):
    instance = app_module.App(tmp_path_factory.mktemp("session") / "progress.db", clock=tk_clock)
    yield instance
    instance.renderer.cancel_tick()
    instance.root.destroy()


@pytest.fixture
def tk_app(shared_app, tk_clock):
    shared_app.controller.dispatch(actions.SwitchPlayer())
    for profile_id, _, _ in shared_app.store.list_profiles():
        shared_app.store.delete_profile(profile_id)
    tk_clock.now = 0.0
    shared_app.controller.dispatch(actions.SwitchPlayer())
    shared_app.root.update()
    yield shared_app
    shared_app.renderer.cancel_tick()
