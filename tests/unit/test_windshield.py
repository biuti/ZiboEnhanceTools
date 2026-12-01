import pytest

from PI_ZiboEnhanceTools.scripts.windshield import (
    DEFAULT_SCHEDULE, ICE_ADDED_DELTA, ICE_SCHEDULE, IDLE_SCHEDULE, Windshield,
    CLEAR_MESSAGE, ICED_MESSAGE, ICY_MESSAGE, NOT_DETECTED_MESSAGE,
)

ICE_DELTA = "sim/flightmodel/failures/window_ice_added_delta"
ICE_UNHEATED = "sim/flightmodel/failures/window_ice_unheated"
BATTERY = "laminar/B738/electric/battery_pos"
ON_GROUND = "sim/flightmodel2/gear/on_ground"


@pytest.fixture
def ws(settings, load):
    load("zibo")
    feature = Windshield(settings)
    feature.enable()
    return feature


@pytest.fixture
def cockpit(sim):
    """cockpit(icy=True, battery=0, ground=True)"""
    def _cockpit(icy=True, battery=0, ground=True) -> None:
        sim.datarefs.update({
            ICE_UNHEATED: 1.0 if icy else 0.0,
            BATTERY: battery,
            ON_GROUND: [1, 1, 1] if ground else [0, 0, 0],
        })
    return _cockpit


def test_other_aircraft_is_left_alone(settings, load, sim):
    load("other")
    ws = Windshield(settings)
    ws.enable()
    assert ws.tick() == DEFAULT_SCHEDULE
    assert ICE_DELTA not in sim.datarefs


def test_cold_and_dark_with_icy_conditions_ices_the_windshield(ws, cockpit, sim):
    cockpit()
    assert ws.tick() == ICE_SCHEDULE
    assert sim.datarefs[ICE_DELTA] == ICE_ADDED_DELTA
    sim.datarefs[ICE_DELTA] = 0.0  # the sim melts it
    assert ws.tick() == ICE_SCHEDULE  # keeps applying while cold and dark
    assert sim.datarefs[ICE_DELTA] == ICE_ADDED_DELTA


def test_no_ice_when_conditions_are_not_icy(ws, cockpit, sim):
    cockpit(icy=False)
    assert ws.tick() == IDLE_SCHEDULE
    assert sim.datarefs[ICE_DELTA] == 0.0
    assert ws.started is False


def test_powered_aircraft_is_never_iced_and_stays_inhibited(ws, cockpit, sim):
    cockpit(battery=1)
    assert ws.tick() == IDLE_SCHEDULE
    assert ws.started is True
    cockpit(battery=0)  # battery switched off again later
    assert ws.tick() == IDLE_SCHEDULE
    assert sim.datarefs[ICE_DELTA] == 0.0


def test_in_the_air_is_not_cold_and_dark(ws, cockpit, sim):
    cockpit(battery=0, ground=False)
    assert ws.tick() == IDLE_SCHEDULE
    assert sim.datarefs[ICE_DELTA] == 0.0


def test_new_aircraft_starts_fresh(ws, cockpit, load, sim):
    cockpit(battery=1)
    ws.tick()
    assert ws.started
    load("levelup")
    cockpit(battery=0)
    assert ws.tick() == ICE_SCHEDULE  # started was reset by the aircraft change
    assert sim.datarefs[ICE_DELTA] == ICE_ADDED_DELTA


def test_disable_resets_started(ws, cockpit):
    cockpit(battery=1)
    ws.tick()
    ws.disable()
    assert ws.started is False and not ws.active


# ---- widget message ----
def test_message_other_aircraft(settings, load):
    load("other")
    ws = Windshield(settings)
    ws.enable()
    ws.tick()
    assert ws.message == NOT_DETECTED_MESSAGE


def test_message_no_icy_conditions(ws, cockpit):
    cockpit(icy=False)
    ws.tick()
    assert ws.message == CLEAR_MESSAGE


def test_message_windshield_iced_at_cold_and_dark(ws, cockpit):
    cockpit()
    ws.tick()
    assert ws.message == ICED_MESSAGE


def test_message_icy_conditions_without_cold_and_dark(ws, cockpit):
    cockpit(battery=1)
    ws.tick()
    assert ws.message == ICY_MESSAGE


def test_message_follows_the_conditions(ws, cockpit):
    cockpit(battery=1)
    ws.tick()
    cockpit(icy=False, battery=1)  # climbed out of the icy layer
    ws.tick()
    assert ws.message == CLEAR_MESSAGE


def test_message_when_disabled(ws):
    ws.disable()
    assert ws.message == "Feature disabled"
