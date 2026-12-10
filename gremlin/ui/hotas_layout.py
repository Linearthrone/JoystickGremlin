# SPDX-License-Identifier: GPL-3.0-only

"""QML model for the T.Flight HOTAS One control layout."""

from __future__ import annotations

from PySide6 import QtCore

import gremlin.ui.type_aliases as ta
from gremlin.hotas_layout import CONTROLS

QML_IMPORT_NAME = "Gremlin.Device"
QML_IMPORT_MAJOR_VERSION = 1


@ta.QmlElement
class HotasLayoutModel(QtCore.QObject):
    """Exposes the fixed T.Flight HOTAS One control positions to QML."""

    def __init__(self, parent: ta.OQO = None) -> None:
        super().__init__(parent)

    @QtCore.Property(list, constant=True)
    def controls(self) -> list[dict[str, str | float | int]]:
        return CONTROLS
