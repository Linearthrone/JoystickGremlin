# SPDX-License-Identifier: GPL-3.0-only

from __future__ import annotations

import logging
import uuid
from dataclasses import (
    dataclass,
    field,
)
from typing import (
    TYPE_CHECKING,
    override,
)
from xml.etree import ElementTree

from PySide6 import QtCore

from action_plugins.double_tap import (
    DoubleTapData,
    DoubleTapFunctor,
)
from action_plugins.tempo import (
    TempoData,
    TempoFunctor,
)
from dill import (
    DILL,
    GUID,
)
from gremlin import (
    types,
    util,
)
from gremlin.base_classes import (
    AbstractActionData,
    AbstractFunctor,
    UserFeedback,
    Value,
)
from gremlin.config import Configuration
from gremlin.error import (
    GremlinError,
    ProfileError,
)
from gremlin.input_cache import (
    Joystick,
)
from gremlin.logical_device import LogicalDevice
from gremlin.profile import Library
from gremlin.types import (
    ActionProperty,
    InputType,
    ModeType,
    PropertyType,
)
from gremlin.ui.action_model import (
    ActionModel,
    SequenceIndex,
    _emit_input_item_changed_later,
)
from gremlin.ui.device import device_and_input_names

if TYPE_CHECKING:
    from gremlin.ui.profile import ActionSequenceModel


_BASE_SLOTS = ("short", "long", "double")
_MODIFIER_KINDS = ("joystick", "logical")


@dataclass
class GestureModifier:
    """A button that must be held for a modifier layer to run."""

    kind: str
    button_id: int
    device_guid: uuid.UUID | None = None

    def label(self) -> str:
        """Returns a name for this button suitable for the mapping UI."""
        if self.kind == "logical":
            identifier = LogicalDevice.Input.Identifier(
                InputType.JoystickButton, self.button_id
            )
            if LogicalDevice().exists(identifier):
                return str(LogicalDevice()[identifier].label)
            return f"Logical button {self.button_id}"
        if self.device_guid is None:
            return f"Button {self.button_id}"
        device_name, input_name = device_and_input_names(
            self.device_guid, InputType.JoystickButton, self.button_id
        )
        return f"{device_name} - {input_name}"


@dataclass
class GestureGroup:
    """Short, long, and double-tap actions, plus the buttons that select them."""

    modifiers: list[GestureModifier] = field(default_factory=list)
    short_actions: list[AbstractActionData] = field(default_factory=list)
    long_actions: list[AbstractActionData] = field(default_factory=list)
    double_actions: list[AbstractActionData] = field(default_factory=list)

    def actions_for(self, slot: str) -> list[AbstractActionData]:
        """Returns the action list for a slot name.

        Args:
            slot: "short", "long", or "double"

        Returns:
            The list of actions in that slot
        """
        if slot == "short":
            return self.short_actions
        if slot == "long":
            return self.long_actions
        if slot == "double":
            return self.double_actions
        raise GremlinError(f"Button gestures: unknown slot '{slot}'")


def _load_actions(
    node: ElementTree.Element, tag: str, library: Library
) -> list[AbstractActionData]:
    container = node.find(tag)
    if container is None:
        return []
    action_ids = util.read_action_ids(container)
    return [library.get_action(action_id) for action_id in action_ids]


def _store_actions(tag: str, actions: list[AbstractActionData]) -> ElementTree.Element:
    return util.create_action_ids(tag, [action.id for action in actions])


class _PassthroughData:
    """Stand-in data so functor-tree walks can read ``child_behavior_type``."""

    child_behavior_type = None


class _IdleFlag:
    """Functor that runs a fixed list of actions and is idle after a release."""

    def __init__(self, actions: list[AbstractActionData]) -> None:
        self.data = _PassthroughData()
        self.functors = {"children": [action.functor(action) for action in actions]}
        self.idle_flag = True

    def __call__(
        self,
        event: types.Event,
        value: Value,
        properties: list[ActionProperty],
    ) -> bool:
        result = any(
            functor(event, value, properties)
            for functor in self.functors["children"]
        )
        self.idle_flag = value.current is not True
        return result

    def reset(self) -> None:
        self.idle_flag = True

    def waiting_for_event(self) -> bool:
        return not self.idle_flag

    def teardown(self) -> None:
        return None


def _quiet_functor(functor: object) -> None:
    """Stops a gesture machine and returns it to its idle state.

    Args:
        functor: a tempo, double-tap, or passthrough functor
    """
    timer = getattr(functor, "timer", None)
    if timer is not None:
        timer.cancel()
        util.join_thread(timer)
    state_machine = getattr(functor, "fsm", None)
    if state_machine is not None:
        state_machine.reset()
    if isinstance(functor, _IdleFlag):
        functor.reset()
    nested = getattr(functor, "functors", None)
    if isinstance(nested, dict):
        for children in nested.values():
            for child in children:
                _quiet_functor(child)


class _GestureMachine:
    """One group's runtime, idle once its press/tap sequence has finished."""

    def __init__(self, functor: object, idle_state: str | None) -> None:
        self.functor = functor
        self._idle_state = idle_state

    def idle(self) -> bool:
        if self._idle_state is None:
            return bool(getattr(self.functor, "idle_flag", True))
        return self.functor.fsm.current_state == self._idle_state

    def __call__(
        self,
        event: types.Event,
        value: Value,
        properties: list[ActionProperty],
    ) -> bool:
        return self.functor(event, value, properties)


def _machine_for(
    group: GestureGroup, long_threshold: float, double_threshold: float
) -> _GestureMachine:
    """Builds the smallest existing gesture machine that covers this group.

    A plain press forwards events immediately. Long press uses Tempo, measured
    from the initial press. Double tap uses Double Tap in exclusive mode, so a
    second press inside the window runs the double-tap actions and a single
    press runs only after that window closes.

    When both are set, Double Tap wraps Tempo. The inner long-press time is the
    remainder of the long-press time after the double-tap window, so a hold
    still becomes a long press at the time the user set.

    Args:
        group: actions and modifiers for one layer
        long_threshold: seconds a hold must last to become a long press
        double_threshold: seconds from the first press in which a second press
            counts as a double tap

    Returns:
        Machine that runs this group
    """
    has_long = len(group.long_actions) > 0
    has_double = len(group.double_actions) > 0
    if not has_long and not has_double:
        return _GestureMachine(_IdleFlag(group.short_actions), None)

    if has_double and has_long:
        tempo = TempoData(InputType.JoystickButton)
        tempo.threshold = max(0.01, long_threshold - double_threshold)
        tempo.activate_on = "release"
        tempo.short_actions = group.short_actions
        tempo.long_actions = group.long_actions
        double = DoubleTapData(InputType.JoystickButton)
        double.threshold = double_threshold
        double.activate_on = "exclusive"
        double.single_actions = [tempo]
        double.double_actions = group.double_actions
        return _GestureMachine(DoubleTapFunctor(double), "neutral")

    if has_double:
        double = DoubleTapData(InputType.JoystickButton)
        double.threshold = double_threshold
        double.activate_on = "exclusive"
        double.single_actions = group.short_actions
        double.double_actions = group.double_actions
        return _GestureMachine(DoubleTapFunctor(double), "neutral")

    tempo = TempoData(InputType.JoystickButton)
    tempo.threshold = long_threshold
    tempo.activate_on = "release"
    tempo.short_actions = group.short_actions
    tempo.long_actions = group.long_actions
    return _GestureMachine(TempoFunctor(tempo), "wait")


class GestureFunctor(AbstractFunctor):
    """Runs short press, long press, double tap, and modifier layers."""

    def __init__(self, action: GestureData) -> None:
        self.data = action
        self._machines = [
            _machine_for(group, action.long_threshold, action.double_threshold)
            for group in action.groups()
        ]
        self._active: _GestureMachine | None = None
        self.functors = {"machines": [machine.functor for machine in self._machines]}

    @override
    def __call__(
        self,
        event: types.Event,
        value: Value,
        properties: list[ActionProperty] = [],
    ) -> bool:
        if value.mode_type == ModeType.Foreign:
            return self._on_foreign(event, value, properties)
        if not isinstance(value.current, bool):
            logging.getLogger("system").warning(
                "Button gestures received a non-button value: "
                f"{type(value.current).__name__}"
            )
            return False

        if self._active is None or self._active.idle():
            self._active = self._machines[self._select_index(event)]
        result = self._active(event, value, properties)
        if self._active.idle():
            self._active = None
            return result
        return True

    @override
    def reset(self) -> None:
        self._active = None
        for machine in self._machines:
            _quiet_functor(machine.functor)

    @override
    def teardown(self) -> None:
        self._active = None

    def _on_foreign(
        self,
        event: types.Event,
        value: Value,
        properties: list[ActionProperty],
    ) -> bool:
        if self._active is not None and not self._active.idle():
            result = self._active(event, value, properties)
            if self._active.idle():
                self._active = None
            return result
        return any(machine(event, value, properties) for machine in self._machines)

    def _select_index(self, event: types.Event) -> int:
        """Picks the layer whose held buttons are the most specific match.

        The base group is index 0. A layer matches when every one of its
        modifier buttons is held. The layer with the most buttons wins, so a
        shift-plus-pinky layer overrides a pinky layer.

        Args:
            event: the button event being dispatched

        Returns:
            Index into ``self._machines``
        """
        best_index = 0
        best_count = 0
        for layer_index, layer in enumerate(self.data.layers):
            if not layer.modifiers:
                continue
            held = all(
                self._modifier_held(modifier, event) for modifier in layer.modifiers
            )
            if held and len(layer.modifiers) > best_count:
                best_count = len(layer.modifiers)
                best_index = layer_index + 1
        return best_index

    def _modifier_held(self, modifier: GestureModifier, event: types.Event) -> bool:
        # The button being mapped cannot be its own modifier.
        if self._is_event_button(modifier, event):
            return False
        if modifier.kind == "logical":
            identifier = LogicalDevice.Input.Identifier(
                InputType.JoystickButton, modifier.button_id
            )
            if not LogicalDevice().exists(identifier):
                return False
            button = LogicalDevice()[identifier]
            return bool(button.is_pressed)
        if modifier.device_guid is None:
            return False
        if not DILL.device_exists(GUID.from_uuid(modifier.device_guid)):
            return False
        try:
            joystick = Joystick()[modifier.device_guid]
            pressed = joystick.button(modifier.button_id).is_pressed
        except GremlinError:
            return False
        return bool(pressed)

    def _is_event_button(self, modifier: GestureModifier, event: types.Event) -> bool:
        if event.event_type != InputType.JoystickButton:
            return False
        if modifier.kind == "logical":
            return (
                event.device_guid == LogicalDevice.device_guid
                and event.identifier == modifier.button_id
            )
        return (
            event.device_guid == modifier.device_guid
            and event.identifier == modifier.button_id
        )


class GestureModel(ActionModel):
    """UI model for short press, long press, double tap, and modifier layers."""

    longThresholdChanged = QtCore.Signal()
    doubleThresholdChanged = QtCore.Signal()
    layersChanged = QtCore.Signal()

    def __init__(
        self,
        data: AbstractActionData,
        sequence_model: ActionSequenceModel,
        action_index: SequenceIndex,
        parent_index: SequenceIndex,
        parent: QtCore.QObject,
    ) -> None:
        super().__init__(data, sequence_model, action_index, parent_index, parent)
        self._revision = 0

    def _qml_path_impl(self) -> str:
        return (
            "file:///"
            + QtCore.QFile("core_plugins:gesture/GestureAction.qml").fileName()
        )

    def _action_behavior(self) -> str:
        return self._sequence_model.get_action_model_by_sidx(
            self._parent_sequence_index.index
        ).actionBehavior

    def _sync(self) -> None:
        self._revision += 1
        self.layersChanged.emit()
        enumeration_index = self._sequence_model.parent().enumeration_index
        self._sequence_model.sync_data()
        _emit_input_item_changed_later(enumeration_index)

    def _set_long_threshold(self, value: float) -> None:
        if self._data.long_threshold != value:
            self._data.long_threshold = value
            self.longThresholdChanged.emit()

    def _set_double_threshold(self, value: float) -> None:
        if self._data.double_threshold != value:
            self._data.double_threshold = value
            self.doubleThresholdChanged.emit()
            self.longThresholdChanged.emit()

    @QtCore.Property(float, fset=_set_long_threshold, notify=longThresholdChanged)
    def longThreshold(self) -> float:
        return self._data.long_threshold

    @QtCore.Property(float, fset=_set_double_threshold, notify=doubleThresholdChanged)
    def doubleThreshold(self) -> float:
        return self._data.double_threshold

    @QtCore.Property(int, notify=layersChanged)
    def layerCount(self) -> int:
        return len(self._data.layers)

    @QtCore.Property(int, notify=layersChanged)
    def revision(self) -> int:
        """Bumps whenever layers or their modifier buttons change."""
        return self._revision

    @QtCore.Property(str, notify=longThresholdChanged)
    def timingWarning(self) -> str:
        if not self._data.timing_is_ambiguous():
            return ""
        return (
            "Long press time is not longer than the double-tap window. "
            "A hold becomes a long press as soon as that window closes."
        )

    @QtCore.Slot(int, result=list)
    def modifierLabels(self, layer_index: int) -> list[str]:
        """Returns the display names of one layer's modifier buttons.

        Args:
            layer_index: index of the modifier layer

        Returns:
            Names in the order the buttons were recorded
        """
        if not 0 <= layer_index < len(self._data.layers):
            return []
        modifiers = self._data.layers[layer_index].modifiers
        return [modifier.label() for modifier in modifiers]

    @QtCore.Slot()
    def addLayer(self) -> None:
        """Adds an empty modifier layer."""
        self._data.layers.append(GestureGroup())
        self._sync()

    @QtCore.Slot(int)
    def removeLayer(self, layer_index: int) -> None:
        """Removes a modifier layer and the actions inside it.

        Args:
            layer_index: index of the layer to remove
        """
        if not 0 <= layer_index < len(self._data.layers):
            return
        del self._data.layers[layer_index]
        self._sync()

    @QtCore.Slot(int, int)
    def removeModifier(self, layer_index: int, modifier_index: int) -> None:
        """Removes one modifier button from a layer.

        Args:
            layer_index: index of the modifier layer
            modifier_index: index of the button inside that layer
        """
        if not 0 <= layer_index < len(self._data.layers):
            return
        modifiers = self._data.layers[layer_index].modifiers
        if not 0 <= modifier_index < len(modifiers):
            return
        del modifiers[modifier_index]
        self._sync()

    @QtCore.Slot(int, list)
    def addModifiers(self, layer_index: int, events: list[types.Event]) -> None:
        """Records joystick or logical buttons as modifiers for a layer.

        Args:
            layer_index: index of the modifier layer
            events: inputs captured from the user
        """
        if not 0 <= layer_index < len(self._data.layers):
            return
        modifiers = self._data.layers[layer_index].modifiers
        added = False
        for event in events:
            modifier = _modifier_from_event(event)
            if modifier is None or _modifier_known(modifiers, modifier):
                continue
            modifiers.append(modifier)
            added = True
        if added:
            self._sync()


def _modifier_from_event(event: types.Event) -> GestureModifier | None:
    if event.event_type != InputType.JoystickButton:
        return None
    if not isinstance(event.identifier, int):
        return None
    if event.device_guid == LogicalDevice.device_guid:
        return GestureModifier("logical", event.identifier, None)
    return GestureModifier("joystick", event.identifier, event.device_guid)


def _modifier_known(
    modifiers: list[GestureModifier], modifier: GestureModifier
) -> bool:
    return any(
        existing.kind == modifier.kind
        and existing.button_id == modifier.button_id
        and existing.device_guid == modifier.device_guid
        for existing in modifiers
    )


class GestureData(AbstractActionData):
    """Short press, long press, double tap, and modifier layers on one button.

    The base group runs when no modifier layer matches. Each layer runs instead
    of the base group while all of its modifier buttons are held. A layer with
    more held buttons wins over a layer with fewer.
    """

    version = 1
    name = "Button gestures"
    tag = "button-gestures"
    icon = "\uf0c9"

    functor = GestureFunctor
    model = GestureModel

    properties = (ActionProperty.ActivateDisabled,)
    input_types = (InputType.JoystickButton, InputType.Keyboard)

    def __init__(self, behavior_type: InputType = InputType.JoystickButton) -> None:
        super().__init__(behavior_type)
        self.base = GestureGroup()
        self.layers: list[GestureGroup] = []
        self.long_threshold = Configuration().value(
            "action", "button-gestures", "long-press"
        )
        self.double_threshold = Configuration().value(
            "action", "button-gestures", "double-tap"
        )

    def groups(self) -> list[GestureGroup]:
        """Returns the base group followed by each modifier layer."""
        return [self.base, *self.layers]

    def timing_is_ambiguous(self) -> bool:
        """Returns whether a hold cannot finish a double tap before a long press.

        Returns:
            True when both gestures are used and the long press is not later
        """
        both = any(
            group.long_actions and group.double_actions for group in self.groups()
        )
        return both and self.long_threshold <= self.double_threshold

    @override
    def _from_xml(self, node: ElementTree.Element, library: Library) -> None:
        self._id = util.read_action_id(node)
        self.base.short_actions = _load_actions(node, "short-actions", library)
        self.base.long_actions = _load_actions(node, "long-actions", library)
        self.base.double_actions = _load_actions(node, "double-actions", library)
        self.long_threshold = util.read_property(
            node, "long-threshold", PropertyType.Float
        )
        self.double_threshold = util.read_property(
            node, "double-threshold", PropertyType.Float
        )
        self.layers = []
        for layer_node in node.findall("layer"):
            group = GestureGroup()
            group.short_actions = _load_actions(layer_node, "short-actions", library)
            group.long_actions = _load_actions(layer_node, "long-actions", library)
            group.double_actions = _load_actions(layer_node, "double-actions", library)
            for modifier_node in layer_node.findall("modifier"):
                group.modifiers.append(_modifier_from_xml(modifier_node))
            self.layers.append(group)

    @override
    def _to_xml(self) -> ElementTree.Element:
        node = util.create_action_node(GestureData.tag, self._id)
        node.append(_store_actions("short-actions", self.base.short_actions))
        node.append(_store_actions("long-actions", self.base.long_actions))
        node.append(_store_actions("double-actions", self.base.double_actions))
        node.append(
            util.create_property_node(
                "long-threshold", self.long_threshold, PropertyType.Float
            )
        )
        node.append(
            util.create_property_node(
                "double-threshold", self.double_threshold, PropertyType.Float
            )
        )
        for group in self.layers:
            node.append(_layer_to_xml(group))
        return node

    @override
    def user_feedback(self) -> list[UserFeedback]:
        feedback: list[UserFeedback] = []
        if self.timing_is_ambiguous():
            feedback.append(
                UserFeedback(
                    UserFeedback.FeedbackType.Warning,
                    "Long press time is not longer than the double-tap window. "
                    "A hold becomes a long press as soon as that window closes.",
                )
            )
        for index, layer in enumerate(self.layers, start=1):
            if not layer.modifiers:
                feedback.append(
                    UserFeedback(
                        UserFeedback.FeedbackType.Warning,
                        f"Modifier layer {index} has no button, so it never runs.",
                    )
                )
        return feedback

    @override
    def swap_uuid(self, old_uuid: uuid.UUID, new_uuid: uuid.UUID) -> bool:
        changed = False
        for layer in self.layers:
            for modifier in layer.modifiers:
                if modifier.kind == "joystick" and modifier.device_guid == old_uuid:
                    modifier.device_guid = new_uuid
                    changed = True
        return changed

    @override
    def _valid_selectors(self) -> list[str]:
        selectors = list(_BASE_SLOTS)
        for index in range(len(self.layers)):
            for slot in _BASE_SLOTS:
                selectors.append(f"layer-{index}-{slot}")
        return selectors

    @override
    def _get_container(self, selector: str | None = None) -> list[AbstractActionData]:
        group, slot = self._selector_target(selector)
        return group.actions_for(slot)

    def _selector_target(self, selector: str | None) -> tuple[GestureGroup, str]:
        if selector in _BASE_SLOTS:
            return self.base, selector
        if selector is not None:
            parts = selector.split("-")
            if (
                len(parts) == 3
                and parts[0] == "layer"
                and parts[1].isdigit()
                and parts[2] in _BASE_SLOTS
            ):
                index = int(parts[1])
                if 0 <= index < len(self.layers):
                    return self.layers[index], parts[2]
        raise GremlinError(f"{self.name}: provided selector '{selector}' is invalid")


def _modifier_from_xml(node: ElementTree.Element) -> GestureModifier:
    kind = util.read_property(node, "kind", PropertyType.String)
    if kind not in _MODIFIER_KINDS:
        raise ProfileError(f"Invalid modifier kind '{kind}'")
    button_id = util.read_property(node, "button-id", PropertyType.Int)
    device_guid = None
    if kind == "joystick":
        device_guid = util.read_property(node, "device-guid", PropertyType.UUID)
    return GestureModifier(kind, button_id, device_guid)


def _layer_to_xml(group: GestureGroup) -> ElementTree.Element:
    node = ElementTree.Element("layer")
    for modifier in group.modifiers:
        modifier_node = ElementTree.Element("modifier")
        modifier_node.append(
            util.create_property_node("kind", modifier.kind, PropertyType.String)
        )
        modifier_node.append(
            util.create_property_node("button-id", modifier.button_id, PropertyType.Int)
        )
        if modifier.kind == "joystick":
            modifier_node.append(
                util.create_property_node(
                    "device-guid", modifier.device_guid, PropertyType.UUID
                )
            )
        node.append(modifier_node)
    node.append(_store_actions("short-actions", group.short_actions))
    node.append(_store_actions("long-actions", group.long_actions))
    node.append(_store_actions("double-actions", group.double_actions))
    return node


create = GestureData

Configuration().register(
    "action",
    "button-gestures",
    "long-press",
    PropertyType.Float,
    0.5,
    "Default hold time, in seconds, before a long press runs.",
    {"min": 0.05, "max": 2.0},
    True,
)

Configuration().register(
    "action",
    "button-gestures",
    "double-tap",
    PropertyType.Float,
    0.25,
    "Default time, in seconds, from the first press in which a second press "
    "counts as a double tap.",
    {"min": 0.05, "max": 1.0},
    True,
)
