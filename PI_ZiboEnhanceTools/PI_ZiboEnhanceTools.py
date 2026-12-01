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
from .scripts import xp, log, create_command, __version__
from .scripts.settings import Settings
from .scripts.widget import SettingsWidget
from .scripts.cabintemp import CabinTemp
from .scripts.crosswindcall import CrossWindCall
from .scripts.windshield import Windshield

# Plugin parameters required from XPPython3
plugin_name = 'ZiboEnhanceTools'
plugin_sig = 'xppython3.ziboenhancetools'
plugin_desc = 'Zibo 737 enhancements: cabin temperature feedback, crosswind call, frozen windshield'

# X-Plane command to open / close the settings window, assignable to a key or a button
COMMAND_NAME = 'ziboenhancetools/settings_window_toggle'
COMMAND_DESC = 'Toggle ZiboEnhanceTools settings window'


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

    def show_widget(self) -> None:
        if self.widget is None:
            self.widget = SettingsWidget(self)
        self.widget.show()

    def toggle_widget(self) -> None:
        if self.menu is None:  # plugin disabled
            return
        if self.widget is not None and self.widget.visible:
            self.widget.hide()
        else:
            self.show_widget()

    def remember_widget_position(self) -> None:
        """Save the window position if the user moved it."""
        if self.widget is None:
            return
        x, y = self.widget.position()
        if (x, y) != (self.settings.get('widget', 'x'), self.settings.get('widget', 'y')):
            self.settings.set('widget', 'x', x)
            self.settings.set('widget', 'y', y)
            self.settings.save()

    def menu_callback(self, menuRef, menuItem) -> None:
        if menuItem == 1:
            self.show_widget()

    def toggle_callback(self, phase, duration) -> int:
        if phase == xp.CommandBegin:
            self.toggle_widget()
        return 1

    def shutdown(self) -> None:
        """Stop everything: safe to call more than once."""
        for feature in self.features.values():
            feature.disable()
        self.remember_widget_position()
        self.settings.save()
        if self.widget is not None:
            self.widget.destroy()
            self.widget = None
        if self.menu is not None:
            xp.destroyMenu(self.menu)
            self.menu = None

    def XPluginStart(self) -> tuple[str, str, str]:
        # created once here: Enable/Disable cycles must not register a second handler (it would toggle twice)
        self.toggle_cb = self.toggle_callback  # keep a reference
        self.command = create_command(COMMAND_NAME, COMMAND_DESC, self.toggle_cb)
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
