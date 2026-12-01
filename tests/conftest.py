"""Shared fixtures.

The fake ``xp`` has to be in sys.modules before the plugin is imported, so it is installed
here, at collection time. Every test then gets a clean simulator and an empty X-Plane folder.
"""

import pytest

from fakes import xp as fake_xp

fake_xp.install()  # before any plugin module is imported: scripts/__init__ binds xp at import time

AIRCRAFTS = {
    "zibo": "/X-Plane 12/Aircraft/Zibo/B737-800X/b738.acf",
    "zibo2": "/X-Plane 12/Aircraft/Zibo/B737-800X-livery/b738.acf",
    "levelup": "/X-Plane 12/Aircraft/LevelUp/737NG Series V2/b738.acf",
    "other": "/X-Plane 12/Aircraft/Laminar Research/Cessna 172SP/Cessna_172SP.acf",
}


@pytest.fixture(autouse=True)
def sim(tmp_path):
    """A fresh fake simulator for every test, with the prefs folder under tmp_path."""
    fake_xp.sim = fake_xp.Sim()
    prefs = tmp_path / "Output" / "preferences"
    prefs.mkdir(parents=True)
    fake_xp.sim.prefs_path = str(prefs / "X-Plane.prf")
    # X-Plane returns a list for array datarefs, the fake would answer 0.0: aircraft on the ground by default
    fake_xp.sim.datarefs["sim/flightmodel2/gear/on_ground"] = [1, 1, 1]
    return fake_xp.sim


@pytest.fixture(autouse=True)
def no_flightloop_errors(sim, request):
    """Features catch their own exceptions (by design), so a bug would only show up in the log:
    fail the test unless it is marked expects_errors."""
    yield
    if request.node.get_closest_marker("expects_errors"):
        return
    errors = [m for m in sim.log if "error in flightloop" in m]
    assert not errors, f"exception swallowed by a flightloop:\n{errors[0]}"


@pytest.fixture
def xp():
    return fake_xp


@pytest.fixture
def load(sim):
    """load('zibo') / load('levelup') / load('other'): the aircraft X-Plane reports as loaded."""
    def _load(name: str) -> None:
        sim.aircraft_path = AIRCRAFTS[name]
    return _load


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    """perf_counter of the timed features, under test control."""
    c = Clock()
    for module in ("cabintemp", "crosswindcall"):
        monkeypatch.setattr(f"PI_ZiboEnhanceTools.scripts.{module}.perf_counter", c)
    return c


@pytest.fixture
def settings(tmp_path):
    from PI_ZiboEnhanceTools.scripts.settings import Settings
    return Settings(tmp_path / "settings.prf")
