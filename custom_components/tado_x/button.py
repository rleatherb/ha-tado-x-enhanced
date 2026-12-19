"""Button platform for Tado X."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from collections.abc import Awaitable, Callable

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import TadoXApiError
from .const import DOMAIN, FEATURE_ENTITY_MAP
from .coordinator import TadoXDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

_RELAY_DHW_KEYS = frozenset({"boost_hot_water", "disable_hot_water", "resume_hot_water_schedule"})


@dataclass(frozen=True, kw_only=True)
class TadoXButtonEntityDescription(ButtonEntityDescription):
    """Describes a Tado X button entity."""

    press_fn: Callable[[TadoXDataUpdateCoordinator], Awaitable[None]]


BUTTON_DESCRIPTIONS: tuple[TadoXButtonEntityDescription, ...] = (
    TadoXButtonEntityDescription(
        key="boost_all",
        translation_key="boost_all",
        icon="mdi:fire",
        press_fn=lambda coordinator: coordinator.api.boost_all_heating(),
    ),
    TadoXButtonEntityDescription(
        key="disable_all",
        translation_key="disable_all",
        icon="mdi:power-off",
        press_fn=lambda coordinator: coordinator.api.disable_all_heating(),
    ),
    TadoXButtonEntityDescription(
        key="resume_schedules",
        translation_key="resume_schedules",
        icon="mdi:calendar-clock",
        press_fn=lambda coordinator: coordinator.api.resume_all_schedules(),
    ),
    TadoXButtonEntityDescription(
        key="boost_hot_water",
        translation_key="boost_hot_water",
        icon="mdi:fire",
        press_fn=lambda coordinator: coordinator.api.boost_domestic_hot_water(),
    ),
    TadoXButtonEntityDescription(
        key="disable_hot_water",
        translation_key="disable_hot_water",
        icon="mdi:power-off",
        press_fn=lambda coordinator: coordinator.api.disable_domestic_hot_water(),
    ),
    TadoXButtonEntityDescription(
        key="resume_hot_water_schedule",
        translation_key="resume_hot_water_schedule",
        icon="mdi:calendar-clock",
        press_fn=lambda coordinator: coordinator.api.resume_domestic_hot_water_schedule(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Tado X button entities."""
    coordinator: TadoXDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities = [
        TadoXButton(coordinator, description)
        for description in BUTTON_DESCRIPTIONS
    ]

    # Per-room schedule refresh buttons (fetch on demand, no polling)
    for room_id in coordinator.data.rooms:
        entities.append(TadoXScheduleRefreshButton(coordinator, room_id))

    for serial, physical_device in coordinator.data.devices.items():
        if physical_device.supports_identify:
            entities.append(TadoXIdentifyDeviceButton(coordinator, serial))

    entities.append(TadoXHomeScheduleRefreshButton(coordinator))
    entities.append(TadoXHolidayRefreshButton(coordinator))
    async_add_entities(entities)

    # Set initial disabled_by state based on feature flags
    from homeassistant.helpers import entity_registry as er
    entity_registry = er.async_get(hass)
    
    # Disable entities based on feature flags
    for entity_id, entity_entry in list(entity_registry.entities.items()):
        # Only process Tado X button entities
        if entity_entry.platform != DOMAIN or entity_entry.domain != "button":
            continue
        
        if entity_entry.config_entry_id != entry.entry_id:
            continue

        # Preserve an explicit user decision to disable an entity.
        if entity_entry.disabled_by not in (None, er.RegistryEntryDisabler.INTEGRATION):
            continue

        if not entity_entry.unique_id:
            continue
        
        # A new OpenTherm relay entity is integration-disabled by default.
        # Preserve that default while Hot Water is enabled, but allow the
        # normal feature-flag path to act when Hot Water is disabled.
        # Do not override previously enabled registry entries: these may
        # reflect explicit existing user choices.
        if (
            coordinator.enable_hot_water
            and coordinator.data
            and coordinator.data.dhw_relay_actions_unverified
            and any(entity_entry.unique_id == f"{coordinator.home_id}_{key}" for key in _RELAY_DHW_KEYS)
        ):
            continue

        # Check if this entity matches a disabled feature
        should_be_disabled = False
        for feature_flag, entity_keys in FEATURE_ENTITY_MAP.items():
            feature_enabled = getattr(coordinator, feature_flag, False)
            
            # Check if entity_key matches any of the disabled feature's keys
            for entity_key in entity_keys:
                if entity_entry.unique_id.endswith(f"_{entity_key}"):
                    if not feature_enabled:
                        should_be_disabled = True
                    break
            
            if should_be_disabled:
                break
        
        # Update disabled state
        if should_be_disabled:
            entity_registry.async_update_entity(
                entity_id,
                disabled_by=er.RegistryEntryDisabler.INTEGRATION,
            )
        else:
            # Make sure it's enabled if the feature is on
            if entity_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION:
                entity_registry.async_update_entity(
                    entity_id,
                    disabled_by=None,
                )


class TadoXButton(CoordinatorEntity[TadoXDataUpdateCoordinator], ButtonEntity):
    """Tado X button entity for quick actions."""

    _attr_has_entity_name = True
    entity_description: TadoXButtonEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        description: TadoXButtonEntityDescription,
    ) -> None:
        """Initialize the button entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.home_id}_{description.key}"
        if (
            description.key in _RELAY_DHW_KEYS
            and coordinator.data
            and coordinator.data.dhw_relay_actions_unverified
        ):
            self._attr_entity_registry_enabled_default = False

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info - buttons belong to the home device."""
        return DeviceInfo(
            identifiers={(DOMAIN, str(self.coordinator.home_id))},
            name=self.coordinator.home_name,
            manufacturer="Tado",
            model="Tado X Home",
        )

    @property
    def available(self) -> bool:
        if self.entity_description.key in _RELAY_DHW_KEYS:
            return super().available and self.coordinator.is_optional_polling_enabled("hot_water")
        return super().available

    async def async_press(self) -> None:
        """Handle the button press."""
        if (self.entity_description.key in _RELAY_DHW_KEYS
                and not self.coordinator.is_optional_polling_enabled("hot_water")):
            raise HomeAssistantError("Hot Water control is unavailable")
        await self.entity_description.press_fn(self.coordinator)
        await self.coordinator.async_request_command_refresh()


async def refresh_room_schedule(
    coordinator: TadoXDataUpdateCoordinator, room_id: int
) -> None:
    """Fetch and compare a room schedule without a coordinator refresh.

    Shared by room buttons and DEV-006.3 actions. Callers decide when to
    refresh coordinator state, so a whole-home operation can refresh once.
    """
    manager = coordinator.schedule_profile_manager
    async with manager._lock(room_id):
        live = await coordinator.api.get_zone_schedule(room_id)
        if not isinstance(live, dict) or not isinstance(live.get("schedule"), list):
            raise HomeAssistantError("Tado did not return a valid Home schedule")
        try:
            await manager.check(room_id, live)
        except Exception as err:
            _LOGGER.warning(
                "Schedule refreshed for home=%s room=%s; "
                "full profile comparison unavailable: %s",
                coordinator.home_id, room_id, err,
            )


class TadoXScheduleRefreshButton(CoordinatorEntity[TadoXDataUpdateCoordinator], ButtonEntity):
    """Button to refresh a room's smart schedule on demand (no polling)."""

    _attr_has_entity_name = True
    _attr_translation_key = "refresh_schedule"
    _attr_name = "Refresh Schedule"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = True

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        room_id: int,
    ) -> None:
        """Initialize the schedule refresh button."""
        super().__init__(coordinator)
        self._room_id = room_id
        self._attr_unique_id = f"{coordinator.home_id}_{room_id}_refresh_schedule"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info - button belongs to the room device."""
        room = self.coordinator.data.rooms.get(self._room_id)
        room_name = room.name if room else f"Room {self._room_id}"

        return DeviceInfo(
            identifiers={(DOMAIN, f"{self.coordinator.home_id}_{self._room_id}")},
            name=room_name,
            manufacturer="Tado",
            model="Tado X Room",
        )

    async def async_press(self) -> None:
        """Refresh this room's schedule and then its coordinator state."""
        await refresh_room_schedule(self.coordinator, self._room_id)
        await self.coordinator.async_request_refresh()


class TadoXHomeScheduleRefreshButton(CoordinatorEntity[TadoXDataUpdateCoordinator], ButtonEntity):
    """Trigger the existing home-wide schedule refresh action."""

    _attr_has_entity_name = True
    _attr_name = "Refresh all room schedules"
    _attr_translation_key = "refresh_schedule_home"
    _attr_icon = "mdi:calendar-refresh"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: TadoXDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.home_id}_refresh_all_room_schedules"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    async def async_press(self) -> None:
        entity = er.async_get(self.hass).async_get(self.entity_id)
        if entity is None or not entity.device_id:
            raise HomeAssistantError("Refresh Schedule control is not attached to a Tado X Home device")
        await self.hass.services.async_call(
            DOMAIN, "refresh_schedule_home", {"device_id": entity.device_id}, blocking=True
        )


class TadoXHolidayRefreshButton(CoordinatorEntity[TadoXDataUpdateCoordinator], ButtonEntity):
    """Request a targeted home holiday mode refresh."""

    _attr_has_entity_name = True
    _attr_name = "Refresh Holiday Mode"
    _attr_translation_key = "refresh_holiday_mode"
    _attr_icon = "mdi:refresh"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.home_id}_refresh_holiday_mode"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    async def async_press(self) -> None:
        await self.coordinator.holiday_mode_manager.refresh(source="button")
        await self.coordinator.async_request_refresh()


class TadoXIdentifyDeviceButton(CoordinatorEntity[TadoXDataUpdateCoordinator], ButtonEntity):
    """Identify a supported physical Tado X device without refreshing state."""

    _attr_has_entity_name = True
    _attr_translation_key = "blink_display"
    _attr_name = "Blink Display"
    _attr_icon = "mdi:flash"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: TadoXDataUpdateCoordinator, serial: str) -> None:
        super().__init__(coordinator)
        self._serial = serial
        self._attr_unique_id = f"{coordinator.home_id}_{serial}_blink_display"

    @property
    def device_info(self) -> DeviceInfo:
        """Attach the button to the existing physical device registry entry."""
        return DeviceInfo(identifiers={(DOMAIN, self._serial)})

    @property
    def available(self) -> bool:
        """Only allow identification while the capability is advertised."""
        device = self.coordinator.data.devices.get(self._serial)
        return super().available and device is not None and device.supports_identify

    async def async_press(self) -> None:
        """Send the tested one-shot identification mutation."""
        device = self.coordinator.data.devices.get(self._serial)
        if device is None or not device.supports_identify:
            raise HomeAssistantError("Selected device does not advertise identification support")
        try:
            await self.coordinator.api.identify_device(self._serial)
        except TadoXApiError as err:
            raise HomeAssistantError(f"Identify device failed: {err}") from err
