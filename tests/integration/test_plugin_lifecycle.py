import pytest
import importlib
import json

from pathlib import Path

from PI_ZiboEnhanceTools.scripts.settings import DEFAULTS

pytestmark = pytest.mark.integration

ON_GROUND = "sim/flightmodel2/gear/on_ground"

# ---- keyboard command ----
COMMAND = "ziboenhancetools/settings_window_toggle"


@pytest.fixture
def Plugin():
    return importlib.import_module("PI_ZiboEnhanceTools.PI_ZiboEnhanceTools").PythonInterface


@pytest.fixture
def prefs(sim) -> Path:
    return Path(sim.prefs_path).parent


@pytest.fixture
def running(Plugin):
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    return p


def test_start_enable_disable_stop(Plugin, sim):
    p = Plugin()
    name, sig, desc = p.XPluginStart()
    assert sig == "xppython3.ziboenhancetools"

    assert p.XPluginEnable() == 1
    assert len(sim.flight_loops) == 3
    assert [i[0] for i in sim.menus[p.menu]["items"]] == ["Settings"]

    p.XPluginDisable()
    assert sim.flight_loops == {} and sim.menus == {}

    p.XPluginEnable()  # enable again after disable
    assert len(sim.flight_loops) == 3

    p.XPluginStop()
    assert sim.flight_loops == {} and sim.menus == {}
    p.XPluginStop()  # second stop is a no-op


def test_stop_saves_settings(running, prefs):
    running.XPluginStop()
    assert (prefs / "ZiboEnhanceTools.prf").is_file()


def test_feature_disabled_in_settings_does_not_start(Plugin, prefs, sim):
    (prefs / "ZiboEnhanceTools.prf").write_text(json.dumps({"windshield": {"enabled": False}}))
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    assert len(sim.flight_loops) == 2
    assert not p.features["windshield"].active
    assert p.features["cabintemp"].active and p.features["crosswind"].active


def test_legacy_cabintemp_settings_are_picked_up(Plugin, prefs):
    (prefs / "zibocabintemp.prf").write_text(json.dumps({"settings": {"enabled": True, "comfort_temp": 24}}))
    assert Plugin().settings.get("cabintemp", "comfort_temp") == 24


def test_set_option_starts_stops_and_saves(running, prefs, sim):
    running.set_option("windshield", "enabled", False)
    assert len(sim.flight_loops) == 2
    assert json.loads((prefs / "ZiboEnhanceTools.prf").read_text())["windshield"]["enabled"] is False

    running.set_option("windshield", "enabled", True)
    assert len(sim.flight_loops) == 3


@pytest.mark.expects_errors
def test_a_failing_feature_does_not_stop_the_others(running, load, sim, monkeypatch):
    from PI_ZiboEnhanceTools.scripts.windshield import Windshield

    def boom(self):
        raise ZeroDivisionError

    monkeypatch.setattr(Windshield, "tick", boom)
    load("zibo")
    sim.datarefs.update({
        "laminar/B738/cabin_temp": 31.0, "laminar/b738/fmodpack/leg_started": 1,
        ON_GROUND: [0, 0, 0], "laminar/B738/controls/gear_handle_down": 1.0,
        "laminar/B738/flt_ctrls/flap_lever": 0.625, "laminar/autopilot/ap_on": 1,
        "laminar/B738/fms/cross_wind": -12,
    })
    sim.run_flight_loops(n=1)

    assert any("Frozen Windshield: error in flightloop" in m for m in sim.log)
    assert "we have 12 knots from the right" in sim.spoken  # CrossWindCall still works
    assert any("starting boarding" in s for s in sim.spoken)  # CabinTemp still works


# ---- settings widget: only the link between widget and features ----
def test_settings_window_opens_from_the_menu(running, xp):
    running.menu_callback(running.menu, 1)
    assert xp.isWidgetVisible(running.widget.window)


def test_close_button_hides_the_window(running, xp):
    running.menu_callback(running.menu, 1)
    w = running.widget
    assert w.handler(xp.Message_CloseButtonPushed, w.window, 0, 0) == 1
    assert not xp.isWidgetVisible(w.window)
    running.menu_callback(running.menu, 1)  # reopened, not rebuilt
    assert running.widget is w and xp.isWidgetVisible(w.window)


def test_feature_checkbox_stops_the_feature(running, xp, sim, prefs):
    running.menu_callback(running.menu, 1)
    w = running.widget
    box, _ = w.checkboxes[2]  # Cabin Temp, Crosswind Call, Frozen Windshield
    xp.setWidgetProperty(box, xp.Property_ButtonState, 0)
    w.handler(xp.Msg_ButtonStateChanged, w.window, box, 0)

    assert not running.features["windshield"].active
    assert len(sim.flight_loops) == 2
    assert json.loads((prefs / "ZiboEnhanceTools.prf").read_text())["windshield"]["enabled"] is False


def test_comfort_temperature_input(running, xp, prefs):
    running.menu_callback(running.menu, 1)
    w = running.widget

    xp.setWidgetDescriptor(w.comfort_input, "24")
    w.handler(xp.Msg_PushButtonPressed, w.window, w.comfort_button, 0)
    assert running.settings.get("cabintemp", "comfort_temp") == 24
    assert json.loads((prefs / "ZiboEnhanceTools.prf").read_text())["cabintemp"]["comfort_temp"] == 24

    xp.setWidgetDescriptor(w.comfort_input, "abc")
    w.handler(xp.Msg_PushButtonPressed, w.window, w.comfort_button, 0)
    assert running.settings.get("cabintemp", "comfort_temp") == 24
    assert xp.getWidgetDescriptor(w.comfort_input) == "24"


def test_widget_shows_the_cabin_status(running, xp, load, sim):
    load("zibo")
    sim.datarefs.update({"laminar/B738/cabin_temp": 24.3, "laminar/b738/fmodpack/leg_started": 0})
    sim.run_flight_loops(n=1)
    running.menu_callback(running.menu, 1)
    w = running.widget
    assert xp.getWidgetDescriptor(w.info_line) == "Boarding not started yet ..."
    assert xp.getWidgetDescriptor(w.temp_value) == "24.3"
    assert xp.getWidgetDescriptor(w.delta_value) == "2.3"

def test_widget_shows_the_crosswind_call(running, xp, load, sim):
    load("zibo")
    sim.datarefs.update({
        ON_GROUND: [0, 0, 0], "laminar/B738/controls/gear_handle_down": 1.0,
        "laminar/B738/flt_ctrls/flap_lever": 0.625, "laminar/autopilot/ap_on": 1,
        "laminar/B738/fms/cross_wind": 8,
    })
    sim.run_flight_loops(n=1)
    running.menu_callback(running.menu, 1)
    assert xp.getWidgetDescriptor(running.widget.crosswind_line) == "we have 8 knots from the left"


def test_windshield_line_in_the_widget(running, xp, load, sim):
    load("zibo")
    sim.datarefs.update({
        "sim/flightmodel/failures/window_ice_unheated": 1.0,
        "laminar/B738/electric/battery_pos": 0, ON_GROUND: [1, 1, 1],
    })
    sim.run_flight_loops(n=1)
    running.show_widget()
    assert xp.getWidgetDescriptor(running.widget.windshield_line) == "Icy conditions: windshield iced"


@pytest.mark.parametrize("index, section", [(3, "cabintemp"), (4, "crosswind")])
def test_voice_calls_checkboxes(running, xp, prefs, index, section):
    running.show_widget()
    w = running.widget
    box, _ = w.checkboxes[index]  # 3 features, then FA calls, then PNF calls
    xp.setWidgetProperty(box, xp.Property_ButtonState, 0)
    w.handler(xp.Msg_ButtonStateChanged, w.window, box, 0)
    assert running.settings.get(section, "calls") is False
    assert json.loads((prefs / "ZiboEnhanceTools.prf").read_text())[section]["calls"] is False
    assert running.features[section].active  # the feature itself keeps running


def test_toggle_command_opens_and_closes_the_window(running, xp, sim):
    toggle = sim.commands[COMMAND]
    toggle(xp.CommandBegin, 0)
    assert xp.isWidgetVisible(running.widget.window)

    toggle(xp.CommandContinue, 0.1)  # holding the key changes nothing
    toggle(xp.CommandEnd, 0.2)
    assert xp.isWidgetVisible(running.widget.window)

    toggle(xp.CommandBegin, 0)
    assert not xp.isWidgetVisible(running.widget.window)


def test_toggle_command_does_nothing_when_the_plugin_is_disabled(running, xp, sim):
    running.XPluginDisable()
    sim.commands[COMMAND](xp.CommandBegin, 0)
    assert running.widget is None


def test_command_is_registered_once_across_enable_cycles(Plugin, monkeypatch):
    registered = []
    monkeypatch.setattr(importlib.import_module("PI_ZiboEnhanceTools.PI_ZiboEnhanceTools"), "create_command",
                        lambda name, *args, **kwargs: registered.append(name))
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    p.XPluginDisable()
    p.XPluginEnable()
    assert registered == [COMMAND]  # a second handler would toggle the window twice


# ---- window position ----
def saved_position(prefs):
    return json.loads((prefs / "ZiboEnhanceTools.prf").read_text())["widget"]


def test_position_is_saved_when_the_window_is_closed(running, sim, prefs):
    running.show_widget()
    sim.widgets[running.widget.window]["geo"][:2] = [150, 800]  # the user drags it
    running.toggle_widget()
    assert saved_position(prefs) == {"x": 150, "y": 800}


def test_position_is_saved_with_the_close_button(running, xp, sim, prefs):
    running.show_widget()
    w = running.widget
    sim.widgets[w.window]["geo"][:2] = [220, 640]
    w.handler(xp.Message_CloseButtonPushed, w.window, 0, 0)
    assert saved_position(prefs) == {"x": 220, "y": 640}


def test_position_is_saved_when_x_plane_quits_with_the_window_open(running, sim, prefs):
    running.show_widget()
    sim.widgets[running.widget.window]["geo"][:2] = [200, 900]
    running.XPluginStop()
    assert saved_position(prefs) == {"x": 200, "y": 900}


def test_window_opens_where_it_was_left(Plugin, xp, prefs):
    (prefs / "ZiboEnhanceTools.prf").write_text(json.dumps({"widget": {"x": 150, "y": 800}}))
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    p.show_widget()
    assert xp.getWidgetGeometry(p.widget.window)[:2] == (150, 800)


def test_off_screen_position_falls_back_to_the_default(Plugin, xp, prefs):
    (prefs / "ZiboEnhanceTools.prf").write_text(json.dumps({"widget": {"x": 5000, "y": 800}}))
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    p.show_widget()
    assert xp.getWidgetGeometry(p.widget.window)[:2] == (DEFAULTS["widget"]["x"], DEFAULTS["widget"]["y"])


def test_without_monitor_information_the_saved_position_is_kept(Plugin, xp, prefs, monkeypatch):
    # X-Plane in windowed mode reports no full screen monitors
    monkeypatch.setattr(xp, "getAllMonitorBoundsGlobal", lambda callback, refCon: None)
    (prefs / "ZiboEnhanceTools.prf").write_text(json.dumps({"widget": {"x": 5000, "y": 800}}))
    p = Plugin()
    p.XPluginStart()
    p.XPluginEnable()
    p.show_widget()
    assert xp.getWidgetGeometry(p.widget.window)[:2] == (5000, 800)


def test_position_is_not_rewritten_when_it_did_not_change(running, prefs):
    running.show_widget()
    running.toggle_widget()
    assert not (prefs / "ZiboEnhanceTools.prf").exists()
