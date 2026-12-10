# SPDX-License-Identifier: GPL-3.0-only

from __future__ import annotations

import sys

sys.path.append(".")

import pathlib

import pytest

from action_plugins.gesture import (
    GestureData,
    GestureGroup,
    GestureModifier,
)
from gremlin import shared_state
from gremlin.logical_device import LogicalDevice
from gremlin.plugin_manager import PluginManager
from gremlin.profile import Profile
from gremlin.types import InputType


def test_gesture_settings_persist() -> None:
    profile = Profile()
    previous = shared_state.current_profile
    shared_state.current_profile = profile
    try:
        gesture = PluginManager().create_instance(
            "Button gestures", InputType.JoystickButton
        )
        assert isinstance(gesture, GestureData)
        gesture.long_threshold = 0.75
        gesture.double_threshold = 0.30
        short = PluginManager().create_instance("Description", InputType.JoystickButton)
        long = PluginManager().create_instance("Description", InputType.JoystickButton)
        assert short is not None and long is not None
        gesture.insert_action(short, "short")
        gesture.insert_action(long, "long")

        restored = GestureData()
        restored.from_xml(gesture.to_xml(), profile.library)
    finally:
        shared_state.current_profile = previous
        LogicalDevice().reset()

    assert restored.long_threshold == pytest.approx(0.75)
    assert restored.double_threshold == pytest.approx(0.30)
    assert restored.base.short_actions[0].id == short.id
    assert restored.base.long_actions[0].id == long.id


def test_profile_roundtrip(tmp_path: pathlib.Path) -> None:
    profile = Profile()
    previous = shared_state.current_profile
    shared_state.current_profile = profile
    try:
        logical = LogicalDevice()
        logical.create(type=InputType.JoystickButton, input_id=1, label="trigger")
        logical.create(type=InputType.JoystickButton, input_id=2, label="pinky")
        item = profile.get_input_item(
            device_guid=LogicalDevice.device_guid,
            input_type=InputType.JoystickButton,
            input_id=1,
            mode=profile.modes.first_mode,
            create_if_missing=True,
        )
        assert item is not None
        root = item.add_action_sequence()
        gesture = PluginManager().create_instance(
            "Button gestures", InputType.JoystickButton
        )
        assert isinstance(gesture, GestureData)
        gesture.long_threshold = 0.45
        gesture.double_threshold = 0.2
        gesture.layers.append(
            GestureGroup(modifiers=[GestureModifier(kind="logical", button_id=2)])
        )
        short = PluginManager().create_instance(
            "Description", InputType.JoystickButton
        )
        long = PluginManager().create_instance(
            "Description", InputType.JoystickButton
        )
        double_tap = PluginManager().create_instance(
            "Description", InputType.JoystickButton
        )
        assert short is not None
        assert long is not None
        assert double_tap is not None
        gesture.insert_action(short, "layer-0-short")
        gesture.insert_action(long, "layer-0-long")
        gesture.insert_action(double_tap, "layer-0-double")
        root.insert_action(gesture, "children")
        path = tmp_path / "gesture.xml"
        profile.to_xml(path)

        loaded = Profile()
        loaded.from_xml(path)
        saved = loaded.assigned_actions_by_type(GestureData)[0]
    finally:
        shared_state.current_profile = previous
        LogicalDevice().reset()

    assert saved.long_threshold == pytest.approx(0.45)
    assert saved.double_threshold == pytest.approx(0.2)
    layer = saved.layers[0]
    assert layer.modifiers[0].kind == "logical"
    assert layer.modifiers[0].button_id == 2
    assert [action.id for action in layer.short_actions] == [short.id]
    assert [action.id for action in layer.long_actions] == [long.id]
    assert [action.id for action in layer.double_actions] == [double_tap.id]
