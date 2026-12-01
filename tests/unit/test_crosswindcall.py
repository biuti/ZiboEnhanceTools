import pytest

from PI_ZiboEnhanceTools.scripts.crosswindcall import (
    MIN_COMPONENT, SHORT_APPROACH_DELTA_TIME, CrossWindCall,
    NOT_DETECTED_MESSAGE, WAITING_MESSAGE, BELOW_MINIMUM_MESSAGE,
)

ON_GROUND = "sim/flightmodel2/gear/on_ground"
GEAR = "laminar/B738/controls/gear_handle_down"
FLAPS = "laminar/B738/flt_ctrls/flap_lever"
AP = "laminar/autopilot/ap_on"
WIND = "laminar/B738/fms/cross_wind"

LATER = SHORT_APPROACH_DELTA_TIME + 1


@pytest.fixture
def cw(settings, load, clock):
    load("zibo")
    feature = CrossWindCall(settings)
    feature.enable()
    return feature


@pytest.fixture
def fly(sim):
    """fly(wind=-12) -> airborne, gear down, flaps 15, autopilot on; keywords override single values."""
    def _fly(wind=-12, ground=(0, 0, 0), gear=1.0, flaps=0.625, ap=1) -> None:
        sim.datarefs.update({WIND: wind, ON_GROUND: list(ground), GEAR: gear, FLAPS: flaps, AP: ap})
    return _fly


@pytest.mark.parametrize("override, expected", [
    ({}, True),
    ({"ground": (0, 0, 1)}, False),  # any wheel on the ground
    ({"gear": 0.0}, False),
    ({"gear": 0.5}, False),  # gear handle must be fully down
    ({"flaps": 0.5}, False),
    ({"flaps": 0.6}, True),
    ({"flaps": 1.0}, True),
])
def test_is_approach(cw, fly, override, expected):
    fly(**override)
    assert cw.detected
    assert cw.is_approach is expected


def test_tick_returns_its_schedule(cw, fly):
    fly()
    assert cw.tick() == cw.schedule


def test_other_aircraft_is_not_served(settings, load, clock, fly, sim):
    load("other")
    fly()
    cw = CrossWindCall(settings)
    cw.enable()
    cw.tick()
    assert sim.spoken == []


@pytest.mark.parametrize("wind, said", [
    (-12, "we have 12 knots from the right"),
    (8, "we have 8 knots from the left"),
    (-MIN_COMPONENT, f"we have {MIN_COMPONENT} knots from the right"),
])
def test_first_call_on_approach(cw, fly, sim, wind, said):
    fly(wind=wind)
    cw.tick()
    assert sim.spoken == [said]


def test_below_minimum_component_is_silent(cw, fly, sim):
    fly(wind=-(MIN_COMPONENT - 1))
    cw.tick()
    assert sim.spoken == []


def test_call_comes_when_the_wind_rises_above_the_minimum(cw, fly, sim):
    fly(wind=-3)
    cw.tick()
    fly(wind=-9)
    cw.tick()
    assert sim.spoken == ["we have 9 knots from the right"]


def test_no_repeat_while_nothing_changes(cw, fly, sim, clock):
    fly()
    cw.tick()
    clock.advance(LATER)
    cw.tick()
    assert len(sim.spoken) == 1


def test_autopilot_disconnect_triggers_a_new_call(cw, fly, sim):
    fly(wind=-12)
    cw.tick()
    fly(wind=-10, ap=0)
    cw.tick()
    assert sim.spoken[-1] == "we have 10 knots from the right"
    cw.tick()
    assert len(sim.spoken) == 2  # disconnect is reported once


def test_autopilot_already_off_at_start_has_no_extra_call(cw, fly, sim):
    fly(ap=0)
    cw.tick()
    cw.tick()
    assert len(sim.spoken) == 1


def test_wind_change_is_reported_only_after_autopilot_off(cw, fly, sim, clock):
    fly(wind=-12)
    cw.tick()
    clock.advance(LATER)
    fly(wind=-15)  # AP still on
    cw.tick()
    assert len(sim.spoken) == 1


def test_wind_change_needs_the_minimum_delay(cw, fly, sim, clock):
    fly(wind=-12, ap=0)
    cw.tick()
    fly(wind=-16, ap=0)
    clock.advance(SHORT_APPROACH_DELTA_TIME - 1)
    cw.tick()
    assert len(sim.spoken) == 1
    clock.advance(2)
    cw.tick()
    assert sim.spoken[-1] == "we have 16 knots from the right"


# The change test uses the SIGNED difference (last - current >= 3): a right wind (negative) is reported
# when it grows, a left wind (positive) when it shrinks. Update these two when/if it becomes abs().
def test_signed_delta_right_wind_growing_is_reported(cw, fly, sim, clock):
    fly(wind=-12, ap=0)
    cw.tick()
    clock.advance(LATER)
    fly(wind=-15, ap=0)
    cw.tick()
    assert len(sim.spoken) == 2


def test_signed_delta_right_wind_dropping_is_not_reported_yet(cw, fly, sim, clock):
    fly(wind=-12, ap=0)
    cw.tick()
    clock.advance(LATER)
    fly(wind=-8, ap=0)
    cw.tick()
    assert len(sim.spoken) == 1


def test_leaving_the_approach_allows_a_new_first_call(cw, fly, sim):
    fly()
    cw.tick()
    fly(ground=(1, 1, 1))  # landed
    cw.tick()
    assert cw.last_time is None
    fly()  # next approach
    cw.tick()
    assert len(sim.spoken) == 2


def test_disable_resets_the_state(cw, fly):
    fly()
    cw.tick()
    cw.disable()
    assert cw.last_time is None and not cw.active

# ---- widget message ----
def test_message_follows_the_situation(cw, fly, sim, clock):
    fly(ground=(1, 1, 1))
    cw.tick()
    assert cw.message == WAITING_MESSAGE

    fly(wind=-3)
    cw.tick()
    assert cw.message == BELOW_MINIMUM_MESSAGE

    fly(wind=-12)
    cw.tick()
    assert cw.message == "we have 12 knots from the right" == sim.spoken[-1]

    fly(wind=-3)  # no new call: the last one stays visible during the approach
    cw.tick()
    assert cw.message == "we have 12 knots from the right"

    fly(ground=(1, 1, 1))
    cw.tick()
    assert cw.message == WAITING_MESSAGE


def test_message_is_what_is_spoken_for_every_call(cw, fly, sim):
    fly(wind=-12)
    cw.tick()
    fly(wind=-10, ap=0)  # AP disconnected: new call
    cw.tick()
    assert cw.message == sim.spoken[-1] == "we have 10 knots from the right"


def test_message_for_other_aircraft_and_disabled(settings, load, clock, fly):
    load("other")
    cw = CrossWindCall(settings)
    cw.enable()
    cw.tick()
    assert cw.message == NOT_DETECTED_MESSAGE
    cw.disable()
    assert cw.message == "Feature disabled"


# ---- PNF calls option ----
def test_calls_default_is_on(cw):
    assert cw.calls is True


def test_calls_off_is_silent_but_the_message_is_shown(cw, fly, sim, settings):
    settings.set("crosswind", "calls", False)
    fly(wind=-12)
    cw.tick()
    assert sim.spoken == []
    assert cw.message == "we have 12 knots from the right"


def test_calls_off_keeps_the_call_logic(cw, fly, sim, settings):
    settings.set("crosswind", "calls", False)
    fly(wind=-12)
    cw.tick()
    fly(wind=-10, ap=0)  # the autopilot disconnect still produces a new message
    cw.tick()
    assert cw.message == "we have 10 knots from the right"
    assert sim.spoken == []


def test_calls_can_be_switched_on_again(cw, fly, sim, settings):
    settings.set("crosswind", "calls", False)
    fly(wind=-12)
    cw.tick()
    settings.set("crosswind", "calls", True)
    fly(wind=-10, ap=0)
    cw.tick()
    assert sim.spoken == ["we have 10 knots from the right"]
