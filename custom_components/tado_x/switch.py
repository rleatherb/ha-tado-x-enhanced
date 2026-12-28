"""Switch platform for Tado X."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .device_info import physical_device_info
from .const import CHILD_LOCK_DEVICE_TYPES, DOMAIN
from .coordinator import TadoXDataUpdateCoordinator, TadoXDevice, TadoXRoom

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Tado X switch entities."""
    coordinator: TadoXDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SwitchEntity] = []

    for device in coordinator.data.devices.values():
        if device.device_type in CHILD_LOCK_DEVICE_TYPES:
            entities.append(TadoXChildLockSwitch(coordinator, device.serial_number))

    # Add open window switch for each room
    for room_id in coordinator.data.rooms:
        entities.append(TadoXOpenWindowSwitch(coordinator, room_id))

    # Add flow temperature auto-adaptation switch if available
    if coordinator.data and coordinator.data.has_flow_temp_control:
        entities.append(TadoXFlowTempAutoAdaptationSwitch(coordinator))

    entities.append(TadoXHolidayModeSwitch(coordinator))
    async_add_entities(entities)


class TadoXChildLockSwitch(CoordinatorEntity[TadoXDataUpdateCoordinator], SwitchEntity):
    """Tado X child lock switch entity."""

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:lock-outline"

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        serial_number: str,
    ) -> None:
        """Initialize the switch entity."""
        super().__init__(coordinator)
        self._serial_number = serial_number
        self._attr_unique_id = f"{serial_number}_child_lock"
        self._attr_translation_key = "child_lock"

    @property
    def _device(self) -> TadoXDevice | None:
        """Get the device data."""
        return self.coordinator.data.devices.get(self._serial_number)

    @property
    def name(self) -> str:
        """Return the name of the switch."""
        return "Child Lock"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the shared physical device registration."""
        return physical_device_info(self.coordinator, self._serial_number)

    @property
    def is_on(self) -> bool | None:
        """Return True if child lock is enabled."""
        device = self._device
        if not device:
            return None
        return device.child_lock_enabled

    async def _async_set_enabled(self, enabled: bool) -> None:
        """Publish the acknowledged value before scheduling readback."""
        await self.coordinator.api.set_child_lock(self._serial_number, enabled)
        device = self._device
        if device is not None:
            device.child_lock_enabled = enabled
            self.coordinator.async_update_listeners()
        self.coordinator.schedule_switch_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXOpenWindowSwitch(CoordinatorEntity[TadoXDataUpdateCoordinator], SwitchEntity):
    """Tado X open window switch entity.

    When on: open window mode is active (heating reduced)
    Turn off: reset/dismiss open window detection
    Turn on: only works if open window was detected by the system
    """

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:window-open-variant"

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        room_id: int,
    ) -> None:
        """Initialize the switch entity."""
        super().__init__(coordinator)
        self._room_id = room_id
        self._attr_unique_id = f"{coordinator.home_id}_{room_id}_open_window"
        self._attr_translation_key = "open_window"

    @property
    def _room(self) -> TadoXRoom | None:
        """Get the room data."""
        return self.coordinator.data.rooms.get(self._room_id)

    @property
    def name(self) -> str:
        """Return the name of the switch."""
        return "Open Window"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        room = self._room
        room_name = room.name if room else f"Room {self._room_id}"

        return DeviceInfo(
            identifiers={(DOMAIN, f"{self.coordinator.home_id}_{self._room_id}")},
            name=room_name,
            manufacturer="Tado",
            model="Tado X Room",
            via_device_id=self.coordinator.parent_device_ids[(DOMAIN, str(self.coordinator.home_id))],
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if open window mode is active."""
        room = self._room
        if not room:
            return None
        return room.open_window_detected

    async def _async_set_enabled(self, enabled: bool) -> None:
        """Publish the acknowledged value before scheduling readback."""
        await self.coordinator.api.set_open_window_detection(self._room_id, enabled)
        room = self._room
        if room is not None:
            if not enabled or not room.open_window_detected:
                room.open_window_ends_at = None
            room.open_window_detected = enabled
            self.coordinator.async_update_listeners()
        self.coordinator.schedule_switch_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXFlowTempAutoAdaptationSwitch(CoordinatorEntity[TadoXDataUpdateCoordinator], SwitchEntity):
    """Tado X flow temperature auto-adaptation switch.

    When enabled, Tado automatically adjusts the max flow temperature
    based on outdoor conditions to improve energy efficiency.
    """

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:auto-fix"
    _attr_translation_key = "flow_temp_auto_adaptation"

    def __init__(self, coordinator: TadoXDataUpdateCoordinator) -> None:
        """Initialize the switch entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.home_id}_flow_temp_auto_adaptation"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info for the home."""
        home_name = self.coordinator.home_name or f"Tado Home {self.coordinator.home_id}"
        return DeviceInfo(
            identifiers={(DOMAIN, str(self.coordinator.home_id))},
            name=home_name,
            manufacturer="Tado",
            model="Tado X Home",
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if auto-adaptation is enabled."""
        data = self.coordinator.data
        if not data or not data.has_flow_temp_control:
            return None
        return data.flow_temp_auto_adaptation

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        data = self.coordinator.data
        return bool(self.coordinator.is_optional_polling_enabled("flow_temp")
                    and data is not None and data.has_flow_temp_control)

    async def _async_set_enabled(self, enabled: bool) -> None:
        """Publish the acknowledged value before scheduling readback."""
        if not self.available:
            raise HomeAssistantError("Flow Temperature control is unavailable")
        await self.coordinator.api.set_flow_temp_auto_adaptation(enabled)
        self.coordinator.acknowledge_flow_auto_adaptation(enabled)
        self.coordinator.schedule_switch_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXHolidayModeSwitch(CoordinatorEntity[TadoXDataUpdateCoordinator], SwitchEntity):
    """Home-level holiday enable switch."""

    _attr_has_entity_name = True
    _attr_name = "Holiday Mode"
    _attr_translation_key = "holiday_mode"
    _attr_icon = "mdi:beach"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.home_id}_holiday_mode"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    @property
    def available(self) -> bool:
        return self.coordinator.holiday_mode_manager.data is not None

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.holiday_mode_manager.data
        return data.get("enabled") if data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.holiday_mode_manager.set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.holiday_mode_manager.set_enabled(False)
