"""
ZiboEnhanceTools - frozen windshield at cold and dark start.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from . import log
from .dref import WindshieldDref
from .feature import Feature

ICE_ADDED_DELTA = 0.99  # full iced windshield
DEFAULT_SCHEDULE = 3  # positive numbers are seconds, 0 disabled, negative numbers are cycles
ICE_SCHEDULE = -1
IDLE_SCHEDULE = 30

# Widget messages
NOT_DETECTED_MESSAGE = "Aircraft not detected"
CLEAR_MESSAGE = "No icy conditions"
ICED_MESSAGE = "Icy conditions: windshield iced"
ICY_MESSAGE = "Icy conditions: no cold and dark start"


class Windshield(Feature):

    key = 'windshield'
    label = 'Frozen Windshield'
    schedule = DEFAULT_SCHEDULE
    dref_class = WindshieldDref

    def __init__(self, settings) -> None:
        super().__init__(settings)
        self.started = False  # started pre flight, to inhibit cold and dark
        self._state = None  # last logged (icy, started), the loop can run every cycle

    def tick(self) -> float:
        if not self.detected:
            self.message = NOT_DETECTED_MESSAGE
            return DEFAULT_SCHEDULE

        icy = self.dref.icy_condition
        if (icy, self.started) != self._state:
            self._state = (icy, self.started)
            log.debug("icy conditions: %s, started: %s", icy, self.started)
        if icy and not self.started:
            if self.dref.cold_and_dark:
                self.dref.add_ice(ICE_ADDED_DELTA)
                self.message = ICED_MESSAGE
                return ICE_SCHEDULE
            self.started = True
        self.message = ICY_MESSAGE if icy else CLEAR_MESSAGE
        return IDLE_SCHEDULE

    def on_disable(self) -> None:
        self.started = False
        self.message = "Feature disabled"

    def on_aircraft_change(self) -> None:
        self.started = False
