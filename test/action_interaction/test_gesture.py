# SPDX-License-Identifier: GPL-3.0-only

from __future__ import annotations

from pathlib import Path

import pytest

from test.action_interaction.conftest import (
    EventSpec,
    JoystickGremlinBot,
)

# The timing input's label is the action and both windows, plus each modifier
# layer. It is shared by every test of that control.
_TIMING = (
    "Button gestures 0.30/0.15 - short: out_short, long: out_long, "
    "double: out_double, pinky: out_pinky, pinky+shift: out_both, "
    "shift: out_shift"
)


def test_short_tap_emits_only_short(
    jgbot: JoystickGremlinBot, profile_dir: Path
) -> None:
    jgbot.load_profile(profile_dir / "gesture.xml")
    # The tap lasts about 0.05s, inside the 0.15s double-tap window, so the
    # short pulse has not fired yet. The 0.30s long press is not reached.
    jgbot.tap_button(_TIMING)
    assert jgbot.event_count() == 0
    assert EventSpec("out_short", True) == jgbot.next_event()
    assert EventSpec("out_short", False) == jgbot.next_event()
    with pytest.raises(jgbot.qtbot.TimeoutError):
        print(jgbot.next_event())


def test_long_hold_emits_only_long(
    jgbot: JoystickGremlinBot, profile_dir: Path
) -> None:
    jgbot.load_profile(profile_dir / "gesture.xml")
    jgbot.press_button(_TIMING)
    # After the 0.15s double-tap window and before the 0.30s long press.
    jgbot.wait(0.22)
    assert jgbot.event_count() == 0
    # After 0.30s and before 0.45s. 0.45s is where the long press lands when
    # the double-tap window is not subtracted from the hold time.
    jgbot.wait(0.16)
    assert jgbot.event_count() == 1
    assert EventSpec("out_long", True) == jgbot.next_event()
    jgbot.release_button(_TIMING)
    assert EventSpec("out_long", False) == jgbot.next_event()
    with pytest.raises(jgbot.qtbot.TimeoutError):
        print(jgbot.next_event())


def test_double_tap_emits_only_double(
    jgbot: JoystickGremlinBot, profile_dir: Path
) -> None:
    # The tap lasts about 0.05s, inside this control's 0.15s double-tap window.
    double_tap = "Button gestures 0.15 - short: out_tap_short, double: out_tap_double"
    jgbot.load_profile(profile_dir / "gesture.xml")
    jgbot.tap_button(double_tap)
    jgbot.press_button(double_tap)
    assert EventSpec("out_tap_double", True) == jgbot.next_event()
    jgbot.release_button(double_tap)
    assert EventSpec("out_tap_double", False) == jgbot.next_event()
    with pytest.raises(jgbot.qtbot.TimeoutError):
        print(jgbot.next_event())


def test_held_modifier_runs_its_layer(
    jgbot: JoystickGremlinBot, profile_dir: Path
) -> None:
    jgbot.load_profile(profile_dir / "gesture.xml")
    jgbot.press_button("pinky")
    jgbot.press_button(_TIMING)
    assert EventSpec("out_pinky", True) == jgbot.next_event()
    jgbot.release_button(_TIMING)
    assert EventSpec("out_pinky", False) == jgbot.next_event()
    jgbot.release_button("pinky")
    with pytest.raises(jgbot.qtbot.TimeoutError):
        print(jgbot.next_event())


def test_more_buttons_wins(jgbot: JoystickGremlinBot, profile_dir: Path) -> None:
    jgbot.load_profile(profile_dir / "gesture.xml")
    jgbot.press_button("pinky")
    jgbot.press_button("shift")
    jgbot.press_button(_TIMING)
    assert EventSpec("out_both", True) == jgbot.next_event()
    jgbot.release_button(_TIMING)
    assert EventSpec("out_both", False) == jgbot.next_event()
    with pytest.raises(jgbot.qtbot.TimeoutError):
        print(jgbot.next_event())
