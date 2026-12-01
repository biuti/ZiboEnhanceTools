"""
ZiboEnhanceTools - crosswind call during approach.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from time import perf_counter

from . import xp, log
from .dref import CrossWindDref
from .feature import Feature

SCHEDULE = 10  # seconds
SHORT_APPROACH_DELTA_TIME = 10  # how often a message can repeat in short final, seconds
MIN_COMPONENT = 6  # minimum crosswind component to trigger aural message, knots
MIN_CROSSWIND_DELTA = 3  # minimum crosswind difference to make a new report, knots
APPROACH_FLAPS = 0.6  # flap lever position: flap 15 = 0.625

# Aural messages
RIGHT_MESSAGE = "from the right"
LEFT_MESSAGE = "from the left"

# Widget messages
NOT_DETECTED_MESSAGE = "Aircraft not detected"
WAITING_MESSAGE = "Waiting for approach ..."
BELOW_MINIMUM_MESSAGE = f"Approach: crosswind below {MIN_COMPONENT} knots"


class CrossWindCall(Feature):

    key = 'crosswind'
    label = 'Crosswind Call'
    schedule = SCHEDULE
    dref_class = CrossWindDref

    def __init__(self, settings) -> None:
        super().__init__(settings)
        self.last_time: float | None = None
        self.last_crosswind = 0
        self.autopilot_disconnected = False

    @property
    def calls(self) -> bool:
        return self.settings.get(self.key, 'calls')

    @property
    def is_approach(self) -> bool:
        """ approach phase: in air, flaps extended >= 15, gears down """
        d = self.dref
        on_ground, flaps, gear_down = d.on_ground, d.flaps, d.gear_down
        log.debug("on ground: %s, flaps: %s, gear down: %s", on_ground, flaps, gear_down)
        return not on_ground and flaps >= APPROACH_FLAPS and gear_down

    def call(self, text: str) -> None:
        if self.calls:
            xp.speakString(text)

    def component_message(self) -> str:
        crosswind = self.dref.crosswind
        component = abs(crosswind)
        if component < MIN_COMPONENT:
            log.debug("crosswind component: %s - no message to say", component)
            return ''
        self.last_crosswind = crosswind
        self.last_time = perf_counter()
        side = RIGHT_MESSAGE if crosswind < 0 else LEFT_MESSAGE
        message = f"we have {component} knots {side}"
        log.debug("crosswind component: %s - message: %s", component, message)
        return message

    def approach_message(self) -> str:
        if not self.last_time:
            log.debug("approach phase detected")
            self.autopilot_disconnected = not self.dref.autopilot_on
            return self.component_message()
        if not self.dref.autopilot_on and not self.autopilot_disconnected:
            log.debug("AP disconnected")
            self.autopilot_disconnected = True
            return self.component_message()
        if (self.autopilot_disconnected
                and self.last_crosswind - self.dref.crosswind >= MIN_CROSSWIND_DELTA
                and perf_counter() - self.last_time > SHORT_APPROACH_DELTA_TIME):
            log.debug("crosswind component changed more than %s", MIN_CROSSWIND_DELTA)
            return self.component_message()
        return ''

    def tick(self) -> float:
        if not self.detected:
            self.message = NOT_DETECTED_MESSAGE
        elif self.is_approach:
            message = self.approach_message()
            if message:
                self.message = message  # the widget always shows the call
                self.call(message)
            elif not self.last_time:
                self.message = BELOW_MINIMUM_MESSAGE  # approach, no call needed yet
        else:
            self.last_time = None  # reset for the next approach
            self.message = WAITING_MESSAGE
        return self.schedule

    def on_disable(self) -> None:
        self.last_time = None
        self.message = "Feature disabled"

    def on_aircraft_change(self) -> None:
        self.last_time = None
