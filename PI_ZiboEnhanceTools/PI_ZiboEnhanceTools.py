"""
ZiboEnhanceTools
X-Plane plugin

Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from pathlib import Path

# same import style used in the other subfolder plugins: adjust this block if needed
from .scripts import xp, log, __version__
from .scripts.settings import Settings
from .scripts.widget import SettingsWidget
from .scripts.cabintemp import CabinTemp
from .scripts.crosswindcall import CrossWindCall
from .scripts.windshield import Windshield

# Plugin parameters required from XPPython3
plugin_name = 'ZiboEnhanceTools'
plugin_sig = 'xppython3.ziboenhancetools'
plugin_desc = 'Zibo 737 enhancements: cabin temperature feedback, crosswind call, frozen windshield'


class PythonInterface:

    def __init__(self) -> None:
        self.version = __version__
        self.plugin_name = f"{plugin_name} - {self.version}"
        self.plugin_sig = plugin_sig
        self.plugin_desc = plugin_desc

        prefs = Path(xp.getPrefsPath()).parent
        self.settings = Settings(prefs / 'ZiboEnhanceTools.prf', legacy_cabintemp=prefs / 'zibocabintemp.prf')
        self.settings.load()

        # every feature is independent: add or remove one here and nothing else changes
        self.features = {f.key: f for f in (
            CabinTemp(self.settings),
            CrossWindCall(self.settings),
            Windshield(self.settings),
        )}

        self.menu = None
        self.widget = None

    def set_option(self, section: str, key: str, value) -> None:
        """Change a setting and save it; the 'enabled' option starts or stops the feature."""
        self.settings.set(section, key, value)
        if key == 'enabled':
            feature = self.features[section]
            feature.enable() if value else feature.disable()
        self.settings.save()

    def menu_callback(self, menuRef, menuItem) -> None:
        if menuItem == 1:
            if self.widget is None:
                self.widget = SettingsWidget(self)
            self.widget.show()

    def shutdown(self) -> None:
        """Stop everything: safe to call more than once."""
        for feature in self.features.values():
            feature.disable()
        self.settings.save()
        if self.widget is not None:
            self.widget.destroy()
            self.widget = None
        if self.menu is not None:
            xp.destroyMenu(self.menu)
            self.menu = None

    def XPluginStart(self) -> tuple[str, str, str]:
        return self.plugin_name, self.plugin_sig, self.plugin_desc

    def XPluginEnable(self) -> int:
        self.menu = xp.createMenu(plugin_name, handler=self.menu_callback)
        xp.appendMenuItem(self.menu, 'Settings', 1)
        for key, feature in self.features.items():
            if self.settings.get(key, 'enabled'):
                feature.enable()
        return 1

    def XPluginDisable(self) -> None:
        self.shutdown()

    def XPluginStop(self) -> None:
        # Called once by X-Plane on quit (or when plugins are exiting as part of reload)
        self.shutdown()
        log.info("settings saved, flightloops, widget, menu destroyed, exiting ...")
