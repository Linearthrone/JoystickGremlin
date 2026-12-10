# SPDX-License-Identifier: GPL-3.0-only

"""Layout of the Thrustmaster T.Flight HOTAS One for the mapping UI.

Button numbers are the DirectInput numbers Joystick Gremlin shows, which match
the numbers printed on the stick. Throttle letters follow the Xbox labels on
buttons 5–8. Axis roles follow the usual DirectInput order for this stick:
roll on X, pitch on Y, throttle on Z, and twist on Z rotation. The throttle
rocker is the slider, and it is absent while the stick is in the combined
4/6-axis mode.
"""

from __future__ import annotations

VENDOR_THRUSTMASTER = 0x044F
PRODUCT_TFLIGHT_HOTAS_ONE = 0xB68C

# Fractions of the layout canvas. x and y are the top-left of each control.
CONTROLS: list[dict[str, str | float | int]] = [
    {
        "key": "axis-3",
        "label": "Throttle",
        "inputType": "axis",
        "inputId": 3,
        "x": 0.02,
        "y": 0.08,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "axis-7",
        "label": "Rocker",
        "inputType": "axis",
        "inputId": 7,
        "x": 0.02,
        "y": 0.18,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "button-10",
        "label": "10",
        "inputType": "button",
        "inputId": 10,
        "x": 0.02,
        "y": 0.28,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-9",
        "label": "9",
        "inputType": "button",
        "inputId": 9,
        "x": 0.25,
        "y": 0.28,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-5",
        "label": "5  X",
        "inputType": "button",
        "inputId": 5,
        "x": 0.02,
        "y": 0.38,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-8",
        "label": "8  Y",
        "inputType": "button",
        "inputId": 8,
        "x": 0.25,
        "y": 0.38,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-6",
        "label": "6  A",
        "inputType": "button",
        "inputId": 6,
        "x": 0.02,
        "y": 0.48,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-7",
        "label": "7  B",
        "inputType": "button",
        "inputId": 7,
        "x": 0.25,
        "y": 0.48,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-13",
        "label": "13",
        "inputType": "button",
        "inputId": 13,
        "x": 0.02,
        "y": 0.58,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-14",
        "label": "14",
        "inputType": "button",
        "inputId": 14,
        "x": 0.25,
        "y": 0.58,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-12",
        "label": "12  View",
        "inputType": "button",
        "inputId": 12,
        "x": 0.02,
        "y": 0.68,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-11",
        "label": "11  Menu",
        "inputType": "button",
        "inputId": 11,
        "x": 0.25,
        "y": 0.68,
        "w": 0.21,
        "h": 0.08,
    },
    {
        "key": "button-15",
        "label": "15",
        "inputType": "button",
        "inputId": 15,
        "x": 0.02,
        "y": 0.78,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "hat-1",
        "label": "POV hat",
        "inputType": "hat",
        "inputId": 1,
        "x": 0.54,
        "y": 0.08,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "button-2",
        "label": "2  Thumb",
        "inputType": "button",
        "inputId": 2,
        "x": 0.54,
        "y": 0.18,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "button-1",
        "label": "1  Trigger",
        "inputType": "button",
        "inputId": 1,
        "x": 0.54,
        "y": 0.28,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "button-3",
        "label": "3  Side",
        "inputType": "button",
        "inputId": 3,
        "x": 0.54,
        "y": 0.38,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "button-4",
        "label": "4  Index",
        "inputType": "button",
        "inputId": 4,
        "x": 0.54,
        "y": 0.48,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "axis-1",
        "label": "Roll",
        "inputType": "axis",
        "inputId": 1,
        "x": 0.54,
        "y": 0.60,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "axis-2",
        "label": "Pitch",
        "inputType": "axis",
        "inputId": 2,
        "x": 0.54,
        "y": 0.70,
        "w": 0.44,
        "h": 0.08,
    },
    {
        "key": "axis-6",
        "label": "Twist",
        "inputType": "axis",
        "inputId": 6,
        "x": 0.54,
        "y": 0.80,
        "w": 0.44,
        "h": 0.08,
    },
]


def matches(name: str, vendor_id: int, product_id: int) -> bool:
    """Returns whether a device is a T.Flight HOTAS One.

    Args:
        name: Device name reported by Windows
        vendor_id: USB vendor id
        product_id: USB product id

    Returns:
        True when the ids or the name identify this stick
    """
    if vendor_id == VENDOR_THRUSTMASTER and product_id == PRODUCT_TFLIGHT_HOTAS_ONE:
        return True
    normalized = name.casefold().replace(".", "").replace("-", " ")
    return "tflight hotas one" in normalized or "t flight hotas one" in normalized


def linear_index(
    axis_indices: list[int],
    button_count: int,
    hat_count: int,
    input_type: str,
    input_id: int,
) -> int:
    """Returns the device-list row for an input, or -1 when the device lacks it.

    Axes are stored by their DirectInput axis index, matching Device's row order:
    axes, then buttons, then hats.

    Args:
        axis_indices: DirectInput axis index of each axis row, in list order
        button_count: Number of buttons on the device
        hat_count: Number of hats on the device
        input_type: "axis", "button", or "hat"
        input_id: Axis index, or 1-based button or hat number

    Returns:
        Linear row index, or -1 when the input is not present
    """
    if input_type == "axis":
        try:
            return axis_indices.index(input_id)
        except ValueError:
            return -1
    if input_type == "button" and 1 <= input_id <= button_count:
        return len(axis_indices) + input_id - 1
    if input_type == "hat" and 1 <= input_id <= hat_count:
        return len(axis_indices) + button_count + input_id - 1
    return -1
