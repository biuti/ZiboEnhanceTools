import pytest

from PI_ZiboEnhanceTools.scripts.feature import Feature


class FakeDref:
    pass


class Dummy(Feature):
    key = "dummy"
    label = "Dummy"
    schedule = 5
    dref_class = FakeDref

    def __init__(self, settings):
        super().__init__(settings)
        self.changes = []  # dref seen by on_aircraft_change, i.e. the OLD one
        self.ticks = 0

    def tick(self):
        self.ticks += 1
        return self.schedule

    def on_aircraft_change(self):
        self.changes.append(self.dref)


@pytest.fixture
def dummy(settings):
    return Dummy(settings)


def test_enable_creates_one_scheduled_loop(dummy, sim):
    dummy.enable()
    dummy.enable()  # idempotent
    assert dummy.active and len(sim.flight_loops) == 1
    assert sim.flight_loops[dummy.loop_id]["interval"] == 5


def test_disable_destroys_the_loop(dummy, sim):
    dummy.enable()
    dummy.disable()
    dummy.disable()  # idempotent
    assert not dummy.active and sim.flight_loops == {}


def test_flight_loop_runs_tick(dummy, sim):
    dummy.enable()
    sim.run_flight_loops(n=3)
    assert dummy.ticks == 3


def test_disable_error_is_logged_not_raised(dummy, sim):
    dummy.on_disable = lambda: 1 / 0
    dummy.enable()
    dummy.disable()
    assert not dummy.active
    assert any("Dummy: error while disabling" in m for m in sim.log)


@pytest.mark.parametrize("name, aircraft", [("zibo", "Zibo"), ("levelup", "LevelUp"), ("other", None)])
def test_aircraft_detection(dummy, load, name, aircraft):
    load(name)
    assert dummy.detected is (aircraft is not None)
    assert dummy.aircraft == aircraft
    assert (dummy.dref is not None) is (aircraft is not None)


def test_aircraft_change_hook_sees_the_old_dref(dummy, load):
    load("zibo")
    assert dummy.detected
    first = dummy.dref
    load("levelup")
    assert dummy.detected
    assert dummy.changes == [None, first]  # first detection, then Zibo -> LevelUp
    assert dummy.dref is not first


def test_same_aircraft_other_path_keeps_the_dref(dummy, load):
    load("zibo")
    dummy.detected
    dref = dummy.dref
    load("zibo2")
    assert dummy.detected
    assert dummy.dref is dref and len(dummy.changes) == 1


def test_dref_creation_failure_is_retried_on_the_next_check(dummy, load):
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise SystemError("datarefs not ready")
        return FakeDref()

    dummy.dref_class = flaky
    load("zibo")
    with pytest.raises(SystemError):
        dummy.detected
    assert dummy.detected  # same aircraft path, but the check is repeated
    assert len(calls) == 2


@pytest.mark.expects_errors
def test_error_in_tick_does_not_escape_the_loop(dummy, sim):
    dummy.tick = lambda: 1 / 0
    dummy.enable()
    assert dummy._loop(0, 0, 0, None) == dummy.schedule
    assert any("Dummy: error in flightloop" in m for m in sim.log)
