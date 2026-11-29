"""
ZiboEnhanceTools - settings widget.
Copyright (c) 2023-2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree.
"""

from . import log, xp

WIDTH = 300
MARGIN = 10
HEADER = 12
ROWS = 11  # lines in the window, see build()


class SettingsWidget:
    """One window: a checkbox per feature, then the options of the features that have some."""

    def __init__(self, app, x: int = 400, y: int = 1000) -> None:
        self.app = app
        _, font_height, _ = xp.getFontDimensions(xp.Font_Proportional) or (10, 10, 0)
        self.line = font_height + 4
        self.checkboxes = []  # (widget, callback)
        self.build(x, y)

    # ---- construction ----
    def build(self, x: int, y: int) -> None:
        height = HEADER + 3 * MARGIN + ROWS * (self.line + MARGIN)
        left, right = x + MARGIN, x + WIDTH - MARGIN
        step = self.line + MARGIN

        self.window = xp.createWidget(
            x, y, x + WIDTH, y - height,
            1, f"ZiboEnhanceTools {self.app.version}", 1, 0, xp.WidgetClass_MainWindow
        )
        xp.setWidgetProperty(self.window, xp.Property_MainWindowHasCloseBoxes, 1)
        xp.setWidgetProperty(self.window, xp.Property_MainWindowType, xp.MainWindowStyle_Translucent)

        t = y - HEADER - MARGIN
        self.caption(left, t, left + 160, 'FEATURES', lit=True)
        for feature in self.app.features.values():
            t -= step
            self.caption(left, t, left + 200, feature.label, lit=True)
            self.checkbox(
                left + 225, t, right, feature.active,
                lambda on, key=feature.key: self.app.set_option(key, 'enabled', on)
            )

        # Cabin Temp options and status
        t -= step + MARGIN
        self.caption(left, t, left + 160, 'CABIN TEMP', lit=True)
        t -= step
        self.info_line = self.caption(left, t, right, '', lit=True)
        t -= step
        # solid sub window first (children are drawn in creation order): unlit captions are black
        # and unreadable on the translucent main window
        box = xp.createWidget(
            left, t + MARGIN // 2, right, t - step - self.line - MARGIN // 2,
            1, '', 0, self.window, xp.WidgetClass_SubWindow
        )
        xp.setWidgetProperty(box, xp.Property_SubWindowType, xp.SubWindowStyle_SubWindow)
        self.caption(left + MARGIN, t, left + 165, 'cabin temperature (°C):')
        self.temp_value = self.caption(left + 175, t, right - MARGIN, '')
        t -= step
        self.caption(left + MARGIN, t, left + 165, 'comfort delta (°C):')
        self.delta_value = self.caption(left + 175, t, right - MARGIN, '')
        t -= step
        self.caption(left, t, left + 160, 'FA calls:', lit=True)
        self.checkbox(
            left + 225, t, right, self.app.settings.get('cabintemp', 'calls'),
            lambda on: self.app.set_option('cabintemp', 'calls', on)
        )
        t -= step
        self.caption(left, t, left + 175, 'comfort temperature (°C):', lit=True)
        self.comfort_input = xp.createWidget(
            left + 175, t, left + 210, t - self.line,
            1, '', 0, self.window, xp.WidgetClass_TextField
        )
        xp.setWidgetProperty(self.comfort_input, xp.Property_MaxCharacters, 2)
        xp.setWidgetProperty(self.comfort_input, xp.Property_TextFieldType, xp.TextTranslucent)
        xp.setWidgetDescriptor(self.comfort_input, str(self.app.settings.get('cabintemp', 'comfort_temp')))
        self.comfort_button = xp.createWidget(
            left + 225, t, right, t - self.line,
            1, "set", 0, self.window, xp.WidgetClass_Button
        )

        self.handler_cb = self.handler  # keep a reference
        xp.addWidgetCallback(self.window, self.handler_cb)
        self.refresh()

    def caption(self, left: int, top: int, right: int, text: str, lit: bool = False):
        widget = xp.createWidget(left, top, right, top - self.line, 1, text, 0, self.window, xp.WidgetClass_Caption)
        if lit:
            xp.setWidgetProperty(widget, xp.Property_CaptionLit, 1)
        return widget

    def checkbox(self, left: int, top: int, right: int, state: bool, callback):
        widget = xp.createWidget(left, top, right, top - self.line, 1, '', 0, self.window, xp.WidgetClass_Button)
        xp.setWidgetProperty(widget, xp.Property_ButtonType, xp.RadioButton)
        xp.setWidgetProperty(widget, xp.Property_ButtonBehavior, xp.ButtonBehaviorCheckBox)
        xp.setWidgetProperty(widget, xp.Property_ButtonState, int(state))
        self.checkboxes.append((widget, callback))
        return widget

    # ---- window ----
    @property
    def visible(self) -> bool:
        return bool(xp.isWidgetVisible(self.window))

    def show(self) -> None:
        if not self.visible:
            xp.showWidget(self.window)

    def destroy(self) -> None:
        xp.destroyWidget(self.window, 1)

    def refresh(self) -> None:
        cabin = self.app.features['cabintemp']
        self.set_text(self.info_line, cabin.message)
        self.set_text(self.temp_value, '-' if cabin.temp is None else str(cabin.temp))
        self.set_text(self.delta_value, '-' if cabin.delta is None else str(cabin.delta))

    @staticmethod
    def set_text(widget, text: str) -> None:
        if xp.getWidgetDescriptor(widget) != text:
            xp.setWidgetDescriptor(widget, text)

    def set_comfort_temp(self) -> None:
        text = xp.getWidgetDescriptor(self.comfort_input).strip()
        try:
            self.app.set_option('cabintemp', 'comfort_temp', int(text))
        except ValueError:
            log.warning("Invalid comfort temperature input: %r", text)
        xp.setWidgetDescriptor(self.comfort_input, str(self.app.settings.get('cabintemp', 'comfort_temp')))
        xp.loseKeyboardFocus(self.comfort_input)

    def handler(self, message, widget, param1, param2) -> int:
        if message == xp.Msg_Destroy:
            return 0

        self.refresh()

        if message == xp.Message_CloseButtonPushed:
            xp.hideWidget(self.window)
            return 1

        if message == xp.Msg_PushButtonPressed and param1 == self.comfort_button:
            self.set_comfort_temp()
            return 1

        if message == xp.Msg_ButtonStateChanged:
            for box, callback in self.checkboxes:
                if param1 == box:
                    callback(bool(xp.getWidgetProperty(box, xp.Property_ButtonState)))
                    return 1

        return 0
