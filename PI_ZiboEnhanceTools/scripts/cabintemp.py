"""
ZiboEnhanceTools - cabin temperature feedback.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from time import perf_counter

from . import xp, log
from .dref import CabinTempDref
from .feature import Feature

SCHEDULE = 10  # seconds
DELTA_TIME = 5  # how often a message can repeat, minutes
DELTA_REQUEST = 4  # degrees C
DELTA_LIMIT = 8  # degrees C

# Aural messages
VERY_HOT_MESSAGE = "it's really hot in the cabin"
TOO_HOT_MESSAGE = "could we cool down the cabin a bit please?"
TOO_COLD_MESSAGE = "passengers are asking for a cozier temperature"
VERY_COLD_MESSAGE = "we are freezing in the cabin"
BOARDING_MESSAGE = "Boarding started ..."
CABIN_NOT_CONDITIONED = "we are starting boarding now. Please, make sure the cabin is conditioned"


def check_temperature(temp: float, comfort_temp: float) -> str:
    delta = temp - comfort_temp
    if delta < -DELTA_LIMIT:
        return VERY_COLD_MESSAGE
    elif delta <= -DELTA_REQUEST:
        return TOO_COLD_MESSAGE
    elif delta > DELTA_LIMIT:
        return VERY_HOT_MESSAGE
    elif delta >= DELTA_REQUEST:
        return TOO_HOT_MESSAGE
    return ''


class CabinTemp(Feature):

    key = 'cabintemp'
    label = 'Cabin Temp'
    schedule = SCHEDULE
    dref_class = CabinTempDref

    def __init__(self, settings) -> None:
        super().__init__(settings)
        self.last_request: float | None = None
        self.temp: float | None = None  # last reading, shown in the widget

    @property
    def comfort_temp(self) -> int:
        return self.settings.get(self.key, 'comfort_temp')

    @property
    def calls(self) -> bool:
        return self.settings.get(self.key, 'calls')

    @property
    def delta(self) -> float | None:
        return None if self.temp is None else round(self.temp - self.comfort_temp, 1)

    def call(self, text: str) -> None:
        if self.calls:
            xp.speakString(f"Captain, {text}")

    def tick(self) -> float:
        if not self.detected:
            self.temp = None
            self.message = "Aircraft not detected"
            return self.schedule

        self.temp = self.dref.cabin_temp
        if self.temp is None:
            self.message = "Cabin temperature unavailable"
            return self.schedule

        log.debug("cabin temp: %s C, delta: %s C", self.temp, self.delta)
        if self.dref.pax_onboard:
            message = check_temperature(self.temp, self.comfort_temp)
            self.message = message or BOARDING_MESSAGE  # widget always shows the current situation
            now = perf_counter()
            if self.last_request is None:
                # boarding just started
                self.last_request = now
                if message:
                    self.call(CABIN_NOT_CONDITIONED)
            elif message and now - self.last_request > DELTA_TIME * 60:
                self.last_request = now
                self.call(message)
        elif self.last_request is not None:
            # reset for turnaround
            self.last_request = None
            self.message = "Passengers disembarked"
        else:
            self.message = "Boarding not started yet ..."
        return self.schedule

    def on_disable(self) -> None:
        self.last_request = None
        self.temp = None
        self.message = "Feature disabled"

    def on_aircraft_change(self) -> None:
        self.last_request = None
