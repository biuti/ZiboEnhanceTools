import pytest

from PI_ZiboEnhanceTools.scripts.cabintemp import (
    BOARDING_MESSAGE, CABIN_NOT_CONDITIONED, DELTA_TIME, TOO_COLD_MESSAGE, TOO_HOT_MESSAGE,
    VERY_COLD_MESSAGE, VERY_HOT_MESSAGE, CabinTemp, check_temperature,
)

TEMP = "laminar/B738/cabin_temp"
PAX = "laminar/b738/fmodpack/leg_started"
REPEAT = DELTA_TIME * 60 + 1  # seconds, just past the repeat interval


@pytest.mark.parametrize("temp, expected", [
    (12.9, VERY_COLD_MESSAGE),  # delta < -8
    (14.0, TOO_COLD_MESSAGE),   # delta = -8 is not "very"
    (17.0, TOO_COLD_MESSAGE),   # delta = -4 is the first request
    (18.1, ''),
    (22.0, ''),
    (25.9, ''),
    (26.0, TOO_HOT_MESSAGE),    # delta = +4
    (29.9, TOO_HOT_MESSAGE),    # delta = +8 is not "very"
    (30.1, VERY_HOT_MESSAGE),
])
def test_check_temperature_thresholds(temp, expected):
    assert check_temperature(temp, 22) == expected


@pytest.fixture
def cab(settings, load, clock):
    load("zibo")
    settings.set("cabintemp", "comfort_temp", 22)  # the thresholds below are written for 22
    feature = CabinTemp(settings)
    feature.enable()
    return feature


@pytest.fixture
def cabin(sim):
    """cabin(31) -> passengers on board, cabin at 31 C; cabin(31, boarding=False) -> nobody on board."""
    def _cabin(temp: float, boarding: bool = True) -> None:
        sim.datarefs.update({TEMP: temp, PAX: 1 if boarding else 0})
    return _cabin


def test_tick_returns_its_schedule(cab, cabin):
    cabin(22, boarding=False)
    assert cab.tick() == cab.schedule


def test_other_aircraft_is_not_served(settings, load, clock):
    load("other")
    cab = CabinTemp(settings)
    cab.enable()
    cab.tick()
    assert cab.message == "Aircraft not detected"
    assert cab.temp is None and cab.delta is None


def test_waiting_for_boarding(cab, cabin, sim):
    cabin(30, boarding=False)
    cab.tick()
    assert cab.message == "Boarding not started yet ..."
    assert sim.spoken == []


def test_boarding_in_range_is_silent(cab, cabin, sim):
    cabin(22)
    cab.tick()
    assert cab.message == BOARDING_MESSAGE
    assert sim.spoken == []


def test_boarding_out_of_range_asks_to_condition_the_cabin(cab, cabin, sim):
    cabin(31)
    cab.tick()
    assert sim.spoken == [f"Captain, {CABIN_NOT_CONDITIONED}"]
    assert cab.message == VERY_HOT_MESSAGE


def test_no_repeat_before_the_interval(cab, cabin, sim, clock):
    cabin(31)
    cab.tick()
    clock.advance(10)
    cab.tick()
    assert len(sim.spoken) == 1


def test_repeat_after_the_interval(cab, cabin, sim, clock):
    cabin(31)
    cab.tick()
    clock.advance(REPEAT)
    cab.tick()
    assert sim.spoken[-1] == f"Captain, {VERY_HOT_MESSAGE}"
    clock.advance(10)
    cab.tick()
    assert len(sim.spoken) == 2  # timer restarted by the repeat


def test_back_in_range_changes_the_widget_message_without_a_call(cab, cabin, sim, clock):
    cabin(31)
    cab.tick()
    cabin(22)
    clock.advance(10)
    cab.tick()
    assert cab.message == BOARDING_MESSAGE
    clock.advance(REPEAT)
    cab.tick()
    assert len(sim.spoken) == 1


def test_widget_message_follows_the_temperature_between_calls(cab, cabin, sim, clock):
    cabin(31)
    cab.tick()
    cabin(10)
    clock.advance(10)
    cab.tick()
    assert cab.message == VERY_COLD_MESSAGE
    assert len(sim.spoken) == 1  # voice still throttled


def test_calls_disabled_keeps_the_widget_but_stays_silent(cab, cabin, sim, settings, clock):
    settings.set("cabintemp", "calls", False)
    cabin(31)
    cab.tick()
    clock.advance(REPEAT)
    cab.tick()
    assert sim.spoken == []
    assert cab.message == VERY_HOT_MESSAGE


def test_comfort_temperature_comes_from_settings(cab, cabin, settings, sim):
    settings.set("cabintemp", "comfort_temp", 31)
    cabin(31)
    cab.tick()
    assert sim.spoken == [] and cab.message == BOARDING_MESSAGE


def test_turnaround_resets_the_boarding_sequence(cab, cabin, sim, clock):
    cabin(31)
    cab.tick()
    cabin(31, boarding=False)
    cab.tick()
    assert cab.message == "Passengers disembarked" and cab.last_request is None
    cab.tick()
    assert cab.message == "Boarding not started yet ..."
    cabin(31)
    cab.tick()
    assert len(sim.spoken) == 2  # new boarding, new first call


def test_delta_is_temperature_minus_comfort(cab, cabin):
    assert cab.delta is None
    cabin(24.3, boarding=False)
    cab.tick()
    assert cab.temp == 24.3 and cab.delta == 2.3


def test_disable_resets_state_and_message(cab, cabin):
    cabin(31)
    cab.tick()
    cab.disable()
    assert cab.message == "Feature disabled"
    assert cab.temp is None and cab.last_request is None and not cab.active
