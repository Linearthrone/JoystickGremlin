# SPDX-License-Identifier: GPL-3.0-only

from __future__ import annotations

from test.application.ui_driver import UiDriver
from test.application.ui_interaction import (
    add_and_select_logical_input,
    find_action,
)


def test_add_button_gestures_creates_the_action(ui: UiDriver) -> None:
    add_and_select_logical_input(ui, "Button")
    ui.click(ui.find_item("addGestureMappingButton"))
    find_action(ui, "Button gestures")
    assert ui.find_all("addGestureMappingButton") == []
