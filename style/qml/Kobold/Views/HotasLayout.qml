// -*- coding: utf-8; -*-
// SPDX-License-Identifier: GPL-3.0-only

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import Gremlin.Device
import Gremlin.UI
import Kobold.Controls
import Kobold.Foundation

// Schematic of the T.Flight HOTAS One. Clicking a control selects that input.
Item {
    id: root

    required property Device device
    property int selectedIndex: -1

    signal controlActivated(int index)

    readonly property HotasLayoutModel _layout: ModelFactory.hotasLayoutModel(root)

    implicitHeight: _flick.contentHeight

    Flickable {
        id: _flick

        anchors.fill: parent
        contentWidth: width
        contentHeight: _canvas.height + Metrics.gapM
        clip: true

        ColumnLayout {
            id: _canvas

            width: _flick.width
            spacing: Metrics.gapS

            Label {
                Layout.fillWidth: true
                Layout.leftMargin: Metrics.gapM
                Layout.rightMargin: Metrics.gapM

                text: "T.Flight HOTAS One"
                font.weight: FontType.semiBold
            }

            Label {
                Layout.fillWidth: true
                Layout.leftMargin: Metrics.gapM
                Layout.rightMargin: Metrics.gapM

                text: "Throttle on the left, stick on the right. Numbers match " +
                      "the buttons in the input list. A control is dimmed when " +
                      "this device does not report it."
                wrapMode: Text.WordWrap
                color: Theme.fgMuted
                font.pixelSize: Metrics.textDetail
            }

            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: Metrics.dp(520)
                Layout.leftMargin: Metrics.gapS
                Layout.rightMargin: Metrics.gapS

                Label {
                    x: width * 0.02
                    y: 0
                    width: parent.width * 0.44
                    text: "Throttle"
                    color: Theme.fgMuted
                    font.pixelSize: Metrics.textDetail
                }

                Label {
                    x: parent.width * 0.54
                    y: 0
                    width: parent.width * 0.44
                    text: "Stick"
                    color: Theme.fgMuted
                    font.pixelSize: Metrics.textDetail
                }

                Repeater {
                    model: root._layout.controls

                    delegate: Button {
                        id: _control

                        required property var modelData

                        readonly property int _row: root.device.linearIndex(
                            modelData.inputType, modelData.inputId
                        )

                        objectName: "hotasControl_" + modelData.key
                        x: parent.width * modelData.x
                        y: parent.height * modelData.y
                        width: parent.width * modelData.w
                        height: parent.height * modelData.h
                        text: modelData.label
                        enabled: _row >= 0
                        checkable: false
                        checked: root.selectedIndex === _row

                        onClicked: () => {
                            if (_row >= 0) {
                                root.controlActivated(_row)
                            }
                        }
                    }
                }
            }
        }
    }
}
