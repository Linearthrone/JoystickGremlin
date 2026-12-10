# SPDX-License-Identifier: GPL-3.0-only

from __future__ import annotations

import sys

sys.path.append(".")

from gremlin.hotas_layout import (
    linear_index,
    matches,
)


def test_recognizes_tflight_hotas_one() -> None:
    assert matches(
        name="Thrustmaster T.Flight Hotas One", vendor_id=0, product_id=0
    )
    assert matches(name="T-Flight-HOTAS-One", vendor_id=0, product_id=0)
    assert matches(name="unrelated", vendor_id=0x044F, product_id=0xB68C)
    assert not matches(name="T.16000M", vendor_id=0x044F, product_id=0xB10A)
    assert not matches(name="T.Flight Hotas X", vendor_id=0, product_id=0)


def test_control_row_matches_device_list_order() -> None:
    axes = [1, 2, 3, 6, 7]
    assert (
        linear_index(
            axis_indices=axes,
            button_count=15,
            hat_count=1,
            input_type="axis",
            input_id=6,
        )
        == 3
    )
    assert (
        linear_index(
            axis_indices=axes,
            button_count=15,
            hat_count=1,
            input_type="button",
            input_id=1,
        )
        == 5
    )
    assert (
        linear_index(
            axis_indices=axes,
            button_count=15,
            hat_count=1,
            input_type="hat",
            input_id=1,
        )
        == 20
    )
    assert (
        linear_index(
            axis_indices=[1, 2, 3, 6],
            button_count=15,
            hat_count=1,
            input_type="axis",
            input_id=7,
        )
        == -1
    )
    assert (
        linear_index(
            axis_indices=axes,
            button_count=14,
            hat_count=1,
            input_type="button",
            input_id=15,
        )
        == -1
    )
