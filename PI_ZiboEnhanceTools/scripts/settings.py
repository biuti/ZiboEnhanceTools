"""
ZiboEnhanceTools - persistent settings.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

import json
from pathlib import Path

from . import log

# one section per feature: a missing or broken section never affects the others
DEFAULTS = {
    'cabintemp': {'enabled': True, 'calls': True, 'comfort_temp': 22},
    'crosswind': {'enabled': True, 'calls': True},
    'windshield': {'enabled': True},
    'widget': {'x': 400, 'y': 800},  # top left corner of the settings window
}


class Settings:
    """JSON settings file, one section per feature."""

    def __init__(self, path: Path, legacy_cabintemp: Path | None = None) -> None:
        self.path = path
        self.legacy_cabintemp = legacy_cabintemp
        self.data = {section: dict(values) for section, values in DEFAULTS.items()}

    def get(self, section: str, key: str):
        return self.data[section][key]

    def set(self, section: str, key: str, value) -> None:
        self.data[section][key] = value

    def load(self) -> bool:
        if not self.path.is_file():
            return self._import_legacy()

        try:
            stored = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(stored, dict):
                raise ValueError("invalid settings format")
        except (OSError, ValueError) as e:  # includes JSONDecodeError and UnicodeDecodeError
            log.warning("Unable to load settings: %s", e)
            return False

        self._merge(stored)
        return True

    def save(self) -> None:
        temp_file = self.path.with_suffix('.tmp')
        try:
            temp_file.write_text(json.dumps(self.data, indent=1), encoding='utf-8')
            temp_file.replace(self.path)
        except OSError as e:
            log.error("Unable to save settings: %s", e)

    def _merge(self, stored: dict) -> None:
        """Take only known keys with the right type, everything else keeps its default."""
        for section, defaults in DEFAULTS.items():
            values = stored.get(section)
            if not isinstance(values, dict):
                continue
            for key, default in defaults.items():
                value = values.get(key, default)
                if type(value) is type(default):
                    self.data[section][key] = value
                else:
                    log.warning("Ignoring invalid setting %s.%s: %r", section, key, value)

    def _import_legacy(self) -> bool:
        """First run after replacing the stand-alone ZiboCabinTemp: keep its settings."""
        if not self.legacy_cabintemp or not self.legacy_cabintemp.is_file():
            return False

        try:
            old = json.loads(self.legacy_cabintemp.read_text(encoding='utf-8')).get('settings', {})
            imported = {'calls': old.get('enabled'), 'comfort_temp': old.get('comfort_temp')}
            self._merge({'cabintemp': {k: v for k, v in imported.items() if v is not None}})
        except (OSError, ValueError, AttributeError) as e:
            log.warning("Unable to import ZiboCabinTemp settings: %s", e)
            return False

        log.info("ZiboCabinTemp settings imported")
        return True
