"""
ZiboEnhanceTools - datarefs.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from . import log, find_dataref

# supported aircrafts: (name, string found in the .acf path)
AIRCRAFTS = (
    ('Zibo', 'B737-800X'),
    ('LevelUp', 'LevelUp'),
)


class Dref:
    """Base class: datarefs are found once from NAMES and read/written safely."""

    NAMES: dict[str, str] = {}

    def __init__(self) -> None:
        self._refs = {key: find_dataref(name) for key, name in self.NAMES.items()}

    def _get(self, key: str, default=None):
        try:
            return self._refs[key].value
        except SystemError as e:
            log.warning("Unable to read %s: %s", self.NAMES[key], e)
            return default

    def _set(self, key: str, value) -> None:
        try:
            self._refs[key].value = value
        except SystemError as e:
            log.warning("Unable to write %s: %s", self.NAMES[key], e)


class CabinTempDref(Dref):

    NAMES = {
        'cabin_temp': 'laminar/B738/cabin_temp',
        'leg_started': 'laminar/b738/fmodpack/leg_started',
    }

    @property
    def cabin_temp(self) -> float | None:
        value = self._get('cabin_temp')
        return None if value is None else round(value, 1)

    @property
    def pax_onboard(self) -> bool:
        return bool(self._get('leg_started', 0))


class CrossWindDref(Dref):

    NAMES = {
        'crosswind': 'laminar/B738/fms/cross_wind',  # knots
        'on_ground': 'sim/flightmodel2/gear/on_ground',  # array[3]
        'gear_handle': 'laminar/B738/controls/gear_handle_down',  # 0.0 - 1.0, 1.0 = down
        'flaps': 'laminar/B738/flt_ctrls/flap_lever',  # 0.0 - 1.0, flap 15 = 0.625
        'autopilot': 'laminar/autopilot/ap_on',  # 0 or 1
    }

    @property
    def crosswind(self) -> int:
        return round(self._get('crosswind', 0))

    @property
    def on_ground(self) -> bool:
        return any(self._get('on_ground', ()))

    @property
    def gear_down(self) -> bool:
        return self._get('gear_handle', 0) == 1.0

    @property
    def flaps(self) -> float:
        return round(self._get('flaps', 0.0), 2)

    @property
    def autopilot_on(self) -> bool:
        return bool(self._get('autopilot', 0))


class WindshieldDref(Dref):

    NAMES = {
        'ice_added_delta': 'sim/flightmodel/failures/window_ice_added_delta',
        'ice_unheated': 'sim/flightmodel/failures/window_ice_unheated',
        'battery_pos': 'laminar/B738/electric/battery_pos',
        'on_ground': 'sim/flightmodel2/gear/on_ground',
    }

    @property
    def icy_condition(self) -> bool:
        return self._get('ice_unheated', 0) > 0

    @property
    def cold_and_dark(self) -> bool:
        # a failed read must not look like cold and dark
        return self._get('battery_pos', 1) == 0 and any(self._get('on_ground', ()))

    def add_ice(self, delta: float) -> None:
        self._set('ice_added_delta', delta)
