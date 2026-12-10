// -*- coding: utf-8; -*-
// SPDX-License-Identifier: GPL-3.0-only

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import Gremlin.ActionPlugins
import Gremlin.Profile
import Kobold.Composites
import Kobold.Controls
import Kobold.Foundation


ColumnLayout {
    id: root

    required property GestureModel action

    spacing: Metrics.gapM

    Label {
        Layout.fillWidth: true

        text: "Tap runs Short press. Hold runs Long press. A second tap inside " +
              "the window runs Double tap. A modifier layer runs instead while " +
              "every button in that layer is held; the layer with the most " +
              "buttons wins."
        wrapMode: Text.WordWrap
        color: Theme.fgMuted
        font.pixelSize: Metrics.textDetail
    }

    RowLayout {
        spacing: Metrics.gapM

        Label {
            text: "Long press after (sec)"
        }

        DoubleSpinBox {
            objectName: "longThresholdSpinBox"

            from: 0.05
            to: 2
            stepSize: 0.05
            decimals: Metrics.defaultDecimalPlaces
            value: root.action.longThreshold

            onValueModified: { root.action.longThreshold = value }
        }

        Spacer {}

        Label {
            text: "Double tap within (sec)"
        }

        DoubleSpinBox {
            objectName: "doubleThresholdSpinBox"

            from: 0.05
            to: 1
            stepSize: 0.05
            decimals: Metrics.defaultDecimalPlaces
            value: root.action.doubleThreshold

            onValueModified: { root.action.doubleThreshold = value }
        }
    }

    Label {
        Layout.fillWidth: true

        visible: root.action.timingWarning !== ""
        text: root.action.timingWarning
        wrapMode: Text.WordWrap
        color: Theme.warning
        font.pixelSize: Metrics.textDetail
    }

    Label {
        text: "No modifier held"
        font.pixelSize: Metrics.textDetail
        font.weight: FontType.semiBold
    }

    GestureSlots {
        Layout.fillWidth: true

        action: root.action
        shortSelector: "short"
        longSelector: "long"
        doubleSelector: "double"
        shortHeader: "Short press"
        longHeader: "Long press"
        doubleHeader: "Double tap"
    }

    Repeater {
        model: root.action.layerCount

        delegate: ColumnLayout {
            required property int index

            Layout.fillWidth: true
            spacing: Metrics.gapM

            RowLayout {
                Layout.fillWidth: true
                spacing: Metrics.gapM

                Label {
                    text: "Modifier layer " + (index + 1)
                    font.pixelSize: Metrics.textDetail
                    font.weight: FontType.semiBold
                }

                Spacer {}

                ToolButton {
                    objectName: "removeModifierLayerButton"

                    icon.name: "delete"

                    onClicked: () => { root.action.removeLayer(index) }
                }
            }

            Label {
                text: "While these buttons are held"
                color: Theme.fgMuted
                font.pixelSize: Metrics.textDetail
            }

            Repeater {
                model: {
                    const _revision = root.action.revision
                    return root.action.modifierLabels(index)
                }

                delegate: RowLayout {
                    required property string modelData
                    required property int index

                    // The row's own index is the modifier. The layer index lives
                    // on the repeater delegate that owns this row.
                    readonly property int layerIndex: parent.index

                    Layout.fillWidth: true
                    spacing: Metrics.gapM

                    Label {
                        objectName: "modifierLabel"

                        text: modelData
                    }

                    Spacer {}

                    ToolButton {
                        objectName: "removeModifierButton"

                        icon.name: "delete"

                        onClicked: () => {
                            root.action.removeModifier(layerIndex, index)
                        }
                    }
                }
            }

            InputCaptureButton {
                objectName: "recordModifierButton"

                variant: "bordered"
                eventTypes: ["button"]
                multipleInputs: true
                text: "Record modifier buttons"

                callback: (inputs) => { root.action.addModifiers(index, inputs) }
            }

            GestureSlots {
                Layout.fillWidth: true

                action: root.action
                shortSelector: "layer-" + index + "-short"
                longSelector: "layer-" + index + "-long"
                doubleSelector: "layer-" + index + "-double"
                shortHeader: "layer" + index + "Short"
                longHeader: "layer" + index + "Long"
                doubleHeader: "layer" + index + "Double"
            }
        }
    }

    Button {
        objectName: "addModifierLayerButton"

        text: "Add modifier layer"
        icon.name: "plus"

        onClicked: () => { root.action.addLayer() }
    }

    component GestureSlots: ColumnLayout {
        required property GestureModel action
        required property string shortSelector
        required property string longSelector
        required property string doubleSelector
        required property string shortHeader
        required property string longHeader
        required property string doubleHeader

        spacing: Metrics.gapM

        SlotHeader {
            Layout.fillWidth: true

            label: "Short press"
            headerName: shortHeader
            actionNames: action.compatibleActions

            onActionRequested: (name) => { action.appendAction(name, shortSelector) }
        }

        ActionList {
            Layout.fillWidth: true

            containerOwner: action
            containerName: shortSelector
        }

        SlotHeader {
            Layout.fillWidth: true

            label: "Long press"
            headerName: longHeader
            actionNames: action.compatibleActions

            onActionRequested: (name) => { action.appendAction(name, longSelector) }
        }

        ActionList {
            Layout.fillWidth: true

            containerOwner: action
            containerName: longSelector
        }

        SlotHeader {
            Layout.fillWidth: true

            label: "Double tap"
            headerName: doubleHeader
            actionNames: action.compatibleActions

            onActionRequested: (name) => { action.appendAction(name, doubleSelector) }
        }

        ActionList {
            Layout.fillWidth: true

            containerOwner: action
            containerName: doubleSelector
        }
    }
}
