"""
ZiboEnhanceTools - feature base class.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from . import log, xp
from .dref import AIRCRAFTS


class Feature:
    """One independent feature: it owns its flight loop, its aircraft detection and its datarefs.

    Nothing here is shared between features, so any of them can be enabled or disabled at any time,
    and an exception in one of them never reaches the others.
    """

    key = ''  # settings section
    label = ''  # shown in the settings widget
    schedule = 10  # positive numbers are seconds, 0 disabled, negative numbers are cycles
    dref_class = None

    def __init__(self, settings) -> None:
        self.settings = settings
        self.loop_id = None
        self._callback = self._loop  # keep a reference, X-Plane must not lose the callback
        self.dref = None
        self.aircraft: str | None = None
        self.acf_path: str | None = None
        self.message = ''  # status text for the settings widget

    @property
    def active(self) -> bool:
        return self.loop_id is not None

    @property
    def detected(self) -> bool:
        """A supported aircraft is loaded and its datarefs are ready."""
        self._check_aircraft()
        return self.dref is not None

    def enable(self) -> None:
        if self.active:
            return
        self.acf_path = None  # force a new aircraft check
        self.loop_id = xp.createFlightLoop(self._callback, phase=1)
        xp.scheduleFlightLoop(self.loop_id, interval=self.schedule)
        log.info("%s enabled, flightloop ID %s", self.label, self.loop_id)

    def disable(self) -> None:
        if not self.active:
            return
        xp.destroyFlightLoop(self.loop_id)
        self.loop_id = None
        try:
            self.on_disable()
        except Exception:
            log.exception("%s: error while disabling", self.label)
        log.info("%s disabled", self.label)

    # ---- to be overridden ----
    def tick(self) -> float:
        """Called by the flight loop: do the work, return the next schedule."""
        raise NotImplementedError

    def on_disable(self) -> None:
        """Reset the feature state."""

    def on_aircraft_change(self) -> None:
        """The loaded aircraft is changing: self.dref is still the old one."""

    # ---- internals ----
    def _loop(self, lastCall, elapsedTime, counter, refCon) -> float:
        try:
            return self.tick()
        except Exception:
            log.exception("%s: error in flightloop", self.label)
            return self.schedule

    def _check_aircraft(self) -> None:
        _, path = xp.getNthAircraftModel(0)
        if path == self.acf_path:
            return

        name = next((n for n, tag in AIRCRAFTS if tag in path), None)
        if name != self.aircraft:
            dref = self.dref_class() if name else None  # may raise: acf_path not updated, next tick retries
            self.on_aircraft_change()
            self.aircraft, self.dref = name, dref
            if name:
                log.info("%s: aircraft detected: %s", self.label, name)
            else:
                log.info("%s: no useful aircraft detected", self.label)
        self.acf_path = path
