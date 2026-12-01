import json

import pytest

from PI_ZiboEnhanceTools.scripts.settings import DEFAULTS, Settings


def test_defaults_without_file(tmp_path):
    s = Settings(tmp_path / "s.prf")
    assert s.load() is False
    assert s.data == DEFAULTS
    s.set("crosswind", "enabled", False)
    assert DEFAULTS["crosswind"]["enabled"] is True  # sections are copied, not shared


def test_save_load_round_trip(tmp_path):
    s = Settings(tmp_path / "s.prf")
    s.set("windshield", "enabled", False)
    s.set("cabintemp", "comfort_temp", 24)
    s.save()
    assert not (tmp_path / "s.tmp").exists()

    again = Settings(tmp_path / "s.prf")
    assert again.load() is True
    assert again.get("windshield", "enabled") is False
    assert again.get("cabintemp", "comfort_temp") == 24
    assert again.get("crosswind", "enabled") is True


def test_legacy_cabintemp_settings_are_imported(tmp_path):
    legacy = tmp_path / "zibocabintemp.prf"
    legacy.write_text(json.dumps({"settings": {"enabled": False, "comfort_temp": 23}}))
    s = Settings(tmp_path / "s.prf", legacy_cabintemp=legacy)
    assert s.load() is True
    assert s.get("cabintemp", "calls") is False
    assert s.get("cabintemp", "comfort_temp") == 23


def test_legacy_with_missing_keys_keeps_defaults(tmp_path):
    legacy = tmp_path / "zibocabintemp.prf"
    legacy.write_text(json.dumps({"settings": {"comfort_temp": 19}}))
    s = Settings(tmp_path / "s.prf", legacy_cabintemp=legacy)
    s.load()
    assert s.get("cabintemp", "comfort_temp") == 19
    assert s.get("cabintemp", "calls") is True


def test_legacy_is_ignored_when_new_file_exists(tmp_path):
    legacy = tmp_path / "zibocabintemp.prf"
    legacy.write_text(json.dumps({"settings": {"comfort_temp": 19}}))
    (tmp_path / "s.prf").write_text(json.dumps({"cabintemp": {"comfort_temp": 22}}))
    s = Settings(tmp_path / "s.prf", legacy_cabintemp=legacy)
    s.load()
    assert s.get("cabintemp", "comfort_temp") == 22


@pytest.mark.parametrize("content", ["{not json", "[1, 2]", ""])
def test_corrupt_file_falls_back_to_defaults(tmp_path, content):
    (tmp_path / "s.prf").write_text(content)
    s = Settings(tmp_path / "s.prf")
    assert s.load() is False
    assert s.data == DEFAULTS


def test_corrupt_legacy_is_not_fatal(tmp_path):
    legacy = tmp_path / "zibocabintemp.prf"
    legacy.write_text("[]")
    s = Settings(tmp_path / "s.prf", legacy_cabintemp=legacy)
    assert s.load() is False
    assert s.data == DEFAULTS


def test_wrong_types_are_ignored_one_by_one(tmp_path, sim):
    (tmp_path / "s.prf").write_text(json.dumps({
        "cabintemp": {"comfort_temp": "hot", "calls": False},
        "crosswind": 5,
        "windshield": {"enabled": "yes"},
    }))
    s = Settings(tmp_path / "s.prf")
    s.load()
    assert s.get("cabintemp", "comfort_temp") == DEFAULTS["cabintemp"]["comfort_temp"]  # invalid -> default
    assert s.get("cabintemp", "calls") is False  # valid sibling is kept
    assert s.get("crosswind", "enabled") is True  # section is not a dict
    assert s.get("windshield", "enabled") is True
    assert any("Ignoring invalid setting" in m for m in sim.log)


def test_bool_is_not_accepted_as_a_number(tmp_path):
    (tmp_path / "s.prf").write_text(json.dumps({"cabintemp": {"comfort_temp": True}}))
    s = Settings(tmp_path / "s.prf")
    s.load()
    assert s.get("cabintemp", "comfort_temp") == DEFAULTS["cabintemp"]["comfort_temp"]


def test_save_error_is_logged_not_raised(tmp_path, sim):
    Settings(tmp_path / "missing_folder" / "s.prf").save()
    assert any("Unable to save settings" in m for m in sim.log)


def test_settings_file_from_an_older_version_gets_the_new_defaults(tmp_path):
    (tmp_path / "s.prf").write_text(json.dumps({"crosswind": {"enabled": False}}))
    s = Settings(tmp_path / "s.prf")
    assert s.load() is True
    assert s.get("crosswind", "enabled") is False
    assert s.get("crosswind", "calls") is True  # PNF calls: on by default
    assert (s.get("widget", "x"), s.get("widget", "y")) == (DEFAULTS["widget"]["x"], DEFAULTS["widget"]["y"])


def test_widget_position_round_trip(tmp_path):
    s = Settings(tmp_path / "s.prf")
    s.set("widget", "x", -1200)  # a monitor on the left has negative coordinates
    s.set("widget", "y", 700)
    s.save()
    again = Settings(tmp_path / "s.prf")
    again.load()
    assert (again.get("widget", "x"), again.get("widget", "y")) == (-1200, 700)


def test_widget_position_with_wrong_type_is_ignored(tmp_path):
    (tmp_path / "s.prf").write_text(json.dumps({"widget": {"x": "left", "y": 700}}))
    s = Settings(tmp_path / "s.prf")
    s.load()
    assert (s.get("widget", "x"), s.get("widget", "y")) == (DEFAULTS["widget"]["x"], 700)
