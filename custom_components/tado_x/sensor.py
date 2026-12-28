"""Sensor platform for Tado X."""
from __future__ import annotations

import logging
from time import monotonic
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.util import dt as dt_util
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .heat_pump import TEMPERATURES, PERCENTAGES, SPACE_MODES, COP_KEYS, discover
from .pump_entity import PumpEntity
from .api_projection import project_daily_api_usage
from .device_info import physical_device_info
from .const import API_QUOTA_FREE_TIER, API_QUOTA_PREMIUM, DOMAIN, FEATURE_ENTITY_MAP
from .coordinator import (
    TadoXData,
    TadoXDataUpdateCoordinator,
    TadoXDevice,
    TadoXRoom,
    TadoXRoomAirComfort,
    TadoXWeather,
)

_LOGGER = logging.getLogger(__name__)


def _get_api_quota(data: TadoXData) -> int:
    """Get the appropriate API quota.

    Prefers real value from API headers if available, falls back to default values.
    """
    if data.api_quota_limit is not None:
        return data.api_quota_limit
    return API_QUOTA_PREMIUM if data.has_auto_assist else API_QUOTA_FREE_TIER


def _get_api_remaining(data: TadoXData) -> int:
    """Get remaining API calls.

    Prefers real value from API headers if available, falls back to calculated value.
    """
    if data.api_quota_remaining is not None:
        return data.api_quota_remaining
    return max(0, _get_api_quota(data) - data.api_calls_today)


@dataclass(frozen=True, kw_only=True)
class TadoXRoomSensorEntityDescription(SensorEntityDescription):
    """Describes a Tado X room sensor entity."""

    value_fn: Callable[[TadoXRoom], Any]


@dataclass(frozen=True, kw_only=True)
class TadoXDeviceSensorEntityDescription(SensorEntityDescription):
    """Describes a Tado X device sensor entity."""

    value_fn: Callable[[TadoXDevice], Any]


@dataclass(frozen=True, kw_only=True)
class TadoXHomeSensorEntityDescription(SensorEntityDescription):
    """Describes a Tado X home sensor entity."""

    value_fn: Callable[[TadoXData], Any]


@dataclass(frozen=True, kw_only=True)
class TadoXWeatherSensorEntityDescription(SensorEntityDescription):
    """Describes a Tado X weather sensor entity."""

    value_fn: Callable[[TadoXWeather], Any]


@dataclass(frozen=True, kw_only=True)
class TadoXAirComfortSensorEntityDescription(SensorEntityDescription):
    """Describes a Tado X air comfort sensor entity."""

    value_fn: Callable[[TadoXRoomAirComfort], Any]


def _format_running_time_hours(room: TadoXRoom) -> float:
    """Convert running time seconds to hours with two decimals."""
    seconds = room.running_time_today_seconds
    return round(seconds / 3600, 2)


def _home_running_time_hours(data: TadoXData) -> float | None:
    """Use Minder's home summary, never a sum of overlapping room durations."""
    summary = data.running_times.get("summary")
    if not isinstance(summary, dict):
        return None
    seconds = summary.get("totalRunningTimeInSeconds")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or seconds < 0:
        return None
    return round(seconds / 3600, 2)


ROOM_SENSORS: tuple[TadoXRoomSensorEntityDescription, ...] = (
    TadoXRoomSensorEntityDescription(
        key="room_id",
        translation_key="room_id",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:identifier",
        value_fn=lambda room: room.room_id,
    ),
    TadoXRoomSensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda room: room.current_temperature,
    ),
    TadoXRoomSensorEntityDescription(
        key="humidity",
        translation_key="humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda room: room.humidity,
    ),
    TadoXRoomSensorEntityDescription(
        key="heating_power",
        translation_key="heating_power",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:radiator",
        value_fn=lambda room: room.heating_power,
    ),
    TadoXRoomSensorEntityDescription(
        key="heating_time_today",
        translation_key="heating_time_today",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:clock-time-four",
        value_fn=_format_running_time_hours,
    ),
    TadoXRoomSensorEntityDescription(
        key="next_schedule_change",
        name="Next Schedule Change",
        translation_key="next_schedule_change",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:calendar-clock",
        value_fn=lambda room: dt_util.parse_datetime(room.next_schedule_change) if room.next_schedule_change else None,
    ),
    TadoXRoomSensorEntityDescription(
        key="next_schedule_temperature",
        name="Next Schedule Temperature",
        translation_key="next_schedule_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        value_fn=lambda room: room.next_schedule_temperature,
    ),
    TadoXRoomSensorEntityDescription(
        key="next_schedule_power",
        name="Next Schedule Power",
        translation_key="next_schedule_power",
        icon="mdi:power",
        value_fn=lambda room: room.next_schedule_power,
    ),
)

DEVICE_SENSORS: tuple[TadoXDeviceSensorEntityDescription, ...] = (
    TadoXDeviceSensorEntityDescription(
        key="battery",
        translation_key="battery",
        device_class=SensorDeviceClass.ENUM,
        options=["normal", "low", "depleted"],
        icon="mdi:battery",
        value_fn=lambda device: device.battery_state.lower() if device.battery_state else None,
    ),
    TadoXDeviceSensorEntityDescription(
        key="device_temperature",
        translation_key="device_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda device: device.temperature_measured,
    ),
    TadoXDeviceSensorEntityDescription(
        key="temperature_offset",
        translation_key="temperature_offset",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer-plus",
        value_fn=lambda device: device.temperature_offset,
    ),
)

def _get_api_usage_percentage(data: TadoXData) -> float:
    """Calculate API usage percentage.

    Uses real values from API headers when available for accurate calculation.
    """
    quota = _get_api_quota(data)
    if quota == 0:
        return 100.0

    # Calculate calls used based on quota and remaining
    if data.api_quota_remaining is not None and data.api_quota_limit is not None:
        # Use real values from headers
        calls_used = data.api_quota_limit - data.api_quota_remaining
    else:
        # Fall back to internal counter
        calls_used = data.api_calls_today

    return round((calls_used / quota) * 100, 1)


def _get_api_estimated_daily_usage(data: TadoXData) -> float | None:
    """Project daily quota consumption from recent API response observations.

    The API client maintains the rolling window independently of entity reads.
    """
    return data.api_rolling_daily_usage


def _get_api_calls_today(data: TadoXData) -> int:
    """Get API calls made today.

    Uses real values from API headers when available.
    """
    if data.api_quota_remaining is not None and data.api_quota_limit is not None:
        # Calculate from real header values
        return data.api_quota_limit - data.api_quota_remaining
    return data.api_calls_today


def _get_api_status(data: TadoXData) -> str:
    """Get API status - OK or RATE_LIMITED."""
    return "RATE_LIMITED" if data.rate_limited else "OK"


def _get_presence_state(data: TadoXData) -> str | None:
    """Get the current presence state (HOME/AWAY)."""
    return data.presence


def _get_presence_mode(data: TadoXData) -> str:
    """Get the presence mode - MANUAL (locked) or AUTO (geofencing)."""
    if data.presence_locked:
        return "MANUAL"
    return "AUTO"

def _get_domestic_hot_water_state(data: TadoXData) -> str:
    """Get the state of DHW (OFF, SCHEDULE_OFF, SCHEDULE_ON, BOOST)."""
    return data.dhw_state;


def _get_dhw_boost_ends(data: TadoXData) -> datetime | None:
    """Return the boost end time as a timezone-aware datetime."""
    if data.dhw_state != "BOOST" or not data.dhw_boost_ends:
        return None
    return dt_util.parse_datetime(data.dhw_boost_ends)


def _get_dhw_next_schedule_change(data: TadoXData) -> datetime | None:
    """Return the next schedule transition while following the schedule."""
    if data.dhw_state not in ("SCHEDULE_ON", "SCHEDULE_OFF"):
        return None
    if not data.dhw_next_schedule_change:
        return None
    return dt_util.parse_datetime(data.dhw_next_schedule_change)


HOME_SENSORS: tuple[TadoXHomeSensorEntityDescription, ...] = (
    TadoXHomeSensorEntityDescription(
        key="heating_time_today",
        translation_key="heating_time_today",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:clock-time-four",
        value_fn=_home_running_time_hours,
    ),
    TadoXHomeSensorEntityDescription(
        key="home_id",
        name="Tado Home ID",
        translation_key="home_id",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:home-account",
        value_fn=lambda data: str(data.home_id),
    ),
    TadoXHomeSensorEntityDescription(
        key="api_calls_today",
        translation_key="api_calls_today",
        icon="mdi:counter",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_api_calls_today,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_quota_remaining",
        translation_key="api_quota_remaining",
        icon="mdi:api",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_api_remaining,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_quota_limit",
        translation_key="api_quota_limit",
        icon="mdi:api",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_api_quota,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_usage_percentage",
        translation_key="api_usage_percentage",
        icon="mdi:percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_api_usage_percentage,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_estimated_daily_usage",
        translation_key="api_estimated_daily_usage",
        icon="mdi:chart-timeline-variant",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_api_estimated_daily_usage,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_theoretical_daily_usage",
        translation_key="api_theoretical_daily_usage",
        icon="mdi:calculator-variant",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: None,  # Calculated from live coordinator settings.
    ),
    TadoXHomeSensorEntityDescription(
        key="api_reset_time",
        translation_key="api_reset_time",
        icon="mdi:clock-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.api_reset_time,
    ),
    TadoXHomeSensorEntityDescription(
        key="api_status",
        translation_key="api_status",
        icon="mdi:api",
        device_class=SensorDeviceClass.ENUM,
        options=["OK", "RATE_LIMITED"],
        value_fn=_get_api_status,
    ),
    TadoXHomeSensorEntityDescription(
        key="dhw_state",
        name="Hot Water State",
        translation_key="dhw_state",
        icon="mdi:water-boiler",
        device_class=SensorDeviceClass.ENUM,
        options=["OFF", "SCHEDULE_OFF", "SCHEDULE_ON", "BOOST", "MANUAL_ON", "MANUAL_OFF", "AWAY_OFF", "AWAY_ON", "HOLIDAY_MODE_OFF", "HOLIDAY_MODE_ON"],
        value_fn=_get_domestic_hot_water_state,
    ),
    TadoXHomeSensorEntityDescription(
        key="presence_state",
        translation_key="presence_state",
        icon="mdi:home-account",
        device_class=SensorDeviceClass.ENUM,
        options=["HOME", "AWAY"],
        value_fn=_get_presence_state,
    ),
    TadoXHomeSensorEntityDescription(
        key="presence_mode",
        translation_key="presence_mode",
        icon="mdi:map-marker-account",
        device_class=SensorDeviceClass.ENUM,
        options=["AUTO", "MANUAL"],
        value_fn=_get_presence_mode,
    ),
    TadoXHomeSensorEntityDescription(
        key="dhw_boost_ends",
        name="Hot water boost ends",
        icon="mdi:timer-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_get_dhw_boost_ends,
    ),
    TadoXHomeSensorEntityDescription(
        key="dhw_next_schedule_change",
        name="Hot water next schedule change",
        icon="mdi:calendar-clock",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_get_dhw_next_schedule_change,
    ),
)

WEATHER_SENSORS: tuple[TadoXWeatherSensorEntityDescription, ...] = (
    TadoXWeatherSensorEntityDescription(
        key="outdoor_temperature",
        translation_key="outdoor_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda weather: weather.outdoor_temperature,
    ),
    TadoXWeatherSensorEntityDescription(
        key="solar_intensity",
        translation_key="solar_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:white-balance-sunny",
        value_fn=lambda weather: weather.solar_intensity,
    ),
    TadoXWeatherSensorEntityDescription(
        key="weather_state",
        translation_key="weather_state",
        device_class=SensorDeviceClass.ENUM,
        options=["SUN", "SUNNY", "CLOUDY", "CLOUDY_PARTLY", "CLOUDY_MOSTLY", "SCATTERED_RAIN", "NIGHT_CLEAR", "NIGHT_CLOUDY", "RAIN", "DRIZZLE", "SNOW", "SCATTERED_SNOW", "FOGGY", "THUNDERSTORMS", "WINDY", "HAIL", "RAIN_HAIL", "RAIN_SNOW", "SCATTERED_RAIN_SNOW", "FREEZING"],
        icon="mdi:weather-partly-cloudy",
        value_fn=lambda weather: weather.weather_state,
    ),
)

AIR_COMFORT_SENSORS: tuple[TadoXAirComfortSensorEntityDescription, ...] = (
    TadoXAirComfortSensorEntityDescription(
        key="air_freshness",
        translation_key="air_freshness",
        device_class=SensorDeviceClass.ENUM,
        options=["humid", "comfy", "dry"],
        icon="mdi:air-filter",
        value_fn=lambda ac: ac.freshness.lower() if ac.freshness else None,
    ),
    TadoXAirComfortSensorEntityDescription(
        key="comfort_level",
        translation_key="comfort_level",
        device_class=SensorDeviceClass.ENUM,
        options=["cold", "comfy", "warm"],
        icon="mdi:thermometer-lines",
        value_fn=lambda ac: ac.comfort_level.lower() if ac.comfort_level else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Tado X sensor entities."""
    coordinator: TadoXDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SensorEntity] = []

    for kind in ("status", "start", "end"):
        entities.append(TadoXHolidaySensor(coordinator, kind))

    # Add home-level sensors (API monitoring)
    for description in HOME_SENSORS:
        if description.key == "heating_time_today" and not coordinator.enable_running_times:
            continue
        entities.append(TadoXHomeSensor(coordinator, description))

    entities.append(TadoXHomeScheduleProfileSensor(coordinator))
    entities.append(TadoXCoordinatorHealthSensor(coordinator))

    # Add weather sensors (only if feature is enabled)
    if coordinator.enable_weather:
        for description in WEATHER_SENSORS:
            entities.append(TadoXWeatherSensor(coordinator, description))

    # Add room sensors
    for room_id in coordinator.data.rooms:
        for description in ROOM_SENSORS:
            # Skip heating_time_today if running times feature is disabled
            if description.key == "heating_time_today" and not coordinator.enable_running_times:
                continue
            entities.append(TadoXRoomSensor(coordinator, room_id, description))

    # Battery sensors remain restricted to devices reporting a battery.
    for device in coordinator.data.devices.values():
        if device.battery_state:  # Only devices with batteries
            for description in DEVICE_SENSORS:
                # Skip device temperature for sensors that don't have it
                if description.key == "device_temperature" and device.temperature_measured is None:
                    continue
                # Skip temperature offset for devices that don't support it (Bridge)
                if description.key == "temperature_offset" and device.temperature_offset is None:
                    continue
                entities.append(TadoXDeviceSensor(coordinator, device.serial_number, description))

    # Add air comfort sensors (per room) - only if feature is enabled
    if coordinator.enable_air_comfort:
        for room_id in coordinator.data.rooms:
            for description in AIR_COMFORT_SENSORS:
                entities.append(TadoXAirComfortSensor(coordinator, room_id, description))

    async_add_entities(entities)

    # Relay receivers have no battery. Discover settings even after a partial first poll.
    added_controls: set[str] = set()

    @callback
    def add_control_modes() -> None:
        for serial, device in coordinator.data.devices.items():
            if serial and device.control_mode and serial not in added_controls:
                added_controls.add(serial)
                async_add_entities([TadoXControlMode(coordinator, serial)])

    add_control_modes()
    entry.async_on_unload(coordinator.async_add_listener(add_control_modes))

    # The optional pair can be enabled live without reloading other entities.
    added_pumps: set[str] = set()

    @callback
    def add_heat_pump_sensors() -> None:
        serial = coordinator.data.heat_pump_serial
        if serial and coordinator.enable_heat_pump and serial not in added_pumps:
            added_pumps.add(serial)
            async_add_entities([TadoXHeatPumpSensor(coordinator, serial, key)
                                for key in ("heat_pump_power", "heat_pump_mode")])

    add_heat_pump_sensors()
    entry.async_on_unload(coordinator.async_add_listener(add_heat_pump_sensors))

    discover(coordinator, entry, async_add_entities, PumpSensor, binary=False)

    # Set initial disabled_by state based on feature flags
    from homeassistant.helpers import entity_registry as er
    entity_registry = er.async_get(hass)
    
    # Disable entities based on feature flags
    for entity_id, entity_entry in list(entity_registry.entities.items()):
        # Only process Tado X sensor entities
        if entity_entry.platform != DOMAIN or entity_entry.domain != "sensor":
            continue
        
        if entity_entry.config_entry_id != entry.entry_id:
            continue

        # Preserve an explicit user decision to disable an entity.
        if entity_entry.disabled_by not in (None, er.RegistryEntryDisabler.INTEGRATION):
            continue

        if not entity_entry.unique_id:
            continue
        
        # New CK04 diagnostics follow their own default and user preferences.
        if entity_entry.unique_id.endswith("_hp_feedback"):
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


class TadoXHomeScheduleProfileSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Overall home profile state derived from existing room comparisons."""

    _attr_has_entity_name = True
    _attr_name = "Schedule profile status"
    _attr_icon = "mdi:calendar-check"

    def __init__(self, coordinator: TadoXDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.home_id}_schedule_profile_status"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    @property
    def native_value(self) -> str | None:
        manager = getattr(self.coordinator, "schedule_profile_manager", None)
        if manager is None or self.coordinator.data is None:
            return None
        configured = getattr(self.coordinator, "configured_room_ids", frozenset())
        rooms = [room_id for room_id in self.coordinator.data.rooms if room_id in configured]
        if not rooms:
            return None
        values = [manager.selected(room_id) for room_id in rooms]
        if "Custom" in values:
            return "Custom"
        return values[0] if len(set(values)) == 1 else "Mixed"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        manager = getattr(self.coordinator, "schedule_profile_manager", None)
        if manager is not None:
            self.async_on_remove(manager.listen(self.async_write_ha_state))


class TadoXHomeSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Tado X home sensor entity."""

    _attr_has_entity_name = True
    entity_description: TadoXHomeSensorEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        description: TadoXHomeSensorEntityDescription,
    ) -> None:
        """Initialize home sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.data.home_id}_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, str(self.coordinator.data.home_id))},
            name=f"{self.coordinator.data.home_name} Home",
            manufacturer="Tado",
        )

    @property
    def available(self) -> bool:
        if self.entity_description.key in ("dhw_state", "dhw_boost_ends", "dhw_next_schedule_change"):
            return super().available and self.coordinator.is_optional_polling_enabled("hot_water")
        return super().available

    def _theoretical_projection(self):
        """Calculate from live settings, not a stale config-entry snapshot."""
        coordinator = self.coordinator
        manager = getattr(coordinator, "schedule_profile_manager", None)
        holiday = getattr(coordinator, "holiday_mode_manager", None)
        return project_daily_api_usage(
            quota=_get_api_quota(coordinator.data),
            main_interval=coordinator._scan_interval,
            multiplier=coordinator.supplementary_poll_multiplier,
            weather=coordinator.enable_weather,
            air_comfort=coordinator.enable_air_comfort,
            running_times=coordinator.enable_running_times,
            flow_temp=coordinator.is_optional_polling_enabled("flow_temp"),
            holiday_mode=bool(holiday and holiday.poll_enabled),
            mobile_devices=coordinator.enable_mobile_devices,
            hot_water=coordinator.is_optional_polling_enabled("hot_water"),
            schedule_enabled=bool(manager and manager.poll_enabled),
            schedule_interval=manager.poll_interval if manager else 3600,
            room_count=len(coordinator.data.rooms),
            heat_pump=coordinator.is_optional_polling_enabled("heat_pump"),
            heat_pump_multiplier=coordinator.heat_pump_multiplier,
            pump_details=coordinator.is_optional_polling_enabled("heat_pump_details"),
            details_multiplier=coordinator.heat_pump_details_multiplier,
            pump_cop=bool(coordinator.is_optional_polling_enabled("heat_pump_details")
                          and coordinator.data.pump_details and coordinator.data.pump_details.efficiency),
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "api_theoretical_daily_usage":
            return None
        projection = self._theoretical_projection()
        if projection is None:
            return None
        return {
            "estimated_calls_per_day": round(projection.total, 1),
            "main_calls_per_day": round(projection.main, 1),
            "supplementary_calls_per_day": round(projection.supplementary, 1),
            "heat_pump_calls_per_day": round(projection.heat_pump, 1),
            "heat_pump_multiplier": self.coordinator.heat_pump_multiplier,
            "heat_pump_details_multiplier": self.coordinator.heat_pump_details_multiplier,
            "heat_pump_details_calls_per_day": round(projection.details, 1),
            "heat_pump_cop_calls_per_day": projection.cop,
            "schedule_calls_per_day": round(projection.schedule, 1),
            "quota_allowance": _get_api_quota(self.coordinator.data),
            "main_poll_interval_seconds": self.coordinator._scan_interval,
            "supplementary_multiplier": self.coordinator.supplementary_poll_multiplier,
            "schedule_poll_interval_seconds": getattr(getattr(self.coordinator, "schedule_profile_manager", None), "poll_interval", None),
            "schedule_polling_enabled": bool(getattr(getattr(self.coordinator, "schedule_profile_manager", None), "poll_enabled", False)),
            "room_count": len(self.coordinator.data.rooms),
        }

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        if self.entity_description.key == "api_theoretical_daily_usage":
            projection = self._theoretical_projection()
            return round(projection.percentage, 1) if projection else None
        return self.entity_description.value_fn(self.coordinator.data)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXWeatherSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Tado X weather sensor entity."""

    _attr_has_entity_name = True
    entity_description: TadoXWeatherSensorEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        description: TadoXWeatherSensorEntityDescription,
    ) -> None:
        """Initialize weather sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.data.home_id}_weather_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, str(self.coordinator.data.home_id))},
            name=f"{self.coordinator.data.home_name} Home",
            manufacturer="Tado",
        )

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        weather = self.coordinator.data.weather
        if not weather:
            return None
        return self.entity_description.value_fn(weather)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXRoomSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Tado X room sensor entity."""

    _attr_has_entity_name = True
    entity_description: TadoXRoomSensorEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        room_id: int,
        description: TadoXRoomSensorEntityDescription,
    ) -> None:
        """Initialize the sensor entity."""
        super().__init__(coordinator)
        self._room_id = room_id
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.home_id}_{room_id}_{description.key}"

    @property
    def _room(self) -> TadoXRoom | None:
        """Get the room data."""
        return self.coordinator.data.rooms.get(self._room_id)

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
    def native_value(self) -> Any:
        """Return the sensor value."""
        room = self._room
        if not room:
            return None
        return self.entity_description.value_fn(room)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXDeviceSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Tado X device sensor entity."""

    _attr_has_entity_name = True
    entity_description: TadoXDeviceSensorEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        serial_number: str,
        description: TadoXDeviceSensorEntityDescription,
    ) -> None:
        """Initialize the sensor entity."""
        super().__init__(coordinator)
        self._serial_number = serial_number
        self.entity_description = description
        self._attr_unique_id = f"{serial_number}_{description.key}"

    @property
    def _device(self) -> TadoXDevice | None:
        """Get the device data."""
        return self.coordinator.data.devices.get(self._serial_number)

    @property
    def device_info(self) -> DeviceInfo:
        """Return the shared physical device registration."""
        return physical_device_info(self.coordinator, self._serial_number)

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        device = self._device
        if not device:
            return None
        return self.entity_description.value_fn(device)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXControlMode(TadoXDeviceSensor):
    """Read the configured relay strategy independently of live heat demand."""

    MODES = {
        "GAS_BOILER": "gas_boiler",
        "UNDERFLOOR_HEATING": "underfloor_heating",
        "HEAT_PUMP": "heat_pump",
        "NO_TEMPERATURE_CONTROL": "continuous_on_request",
    }

    def __init__(self, coordinator: TadoXDataUpdateCoordinator, serial: str) -> None:
        super().__init__(coordinator, serial, TadoXDeviceSensorEntityDescription(
            key="control_mode",
            translation_key="control_mode",
            entity_category=EntityCategory.DIAGNOSTIC,
            icon="mdi:tune-variant",
            device_class=SensorDeviceClass.ENUM,
            options=[*self.MODES.values(), "other"],
            value_fn=lambda device: TadoXControlMode.MODES.get(device.control_mode, "other")
            if device.control_mode else None,
        ))
        self._attr_unique_id = f"{coordinator.home_id}_{serial}_control_mode"

    @property
    def available(self) -> bool:
        device = self._device
        return bool(super().available and device and device.control_mode)

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        device = self._device
        attrs = {}
        if device and device.therm_interface_type:
            attrs["interface_type"] = device.therm_interface_type
        if device and device.control_mode and device.control_mode not in self.MODES:
            attrs["raw_control_mode"] = device.control_mode
        return attrs


class TadoXAirComfortSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Tado X air comfort sensor entity."""

    _attr_has_entity_name = True
    entity_description: TadoXAirComfortSensorEntityDescription

    def __init__(
        self,
        coordinator: TadoXDataUpdateCoordinator,
        room_id: int,
        description: TadoXAirComfortSensorEntityDescription,
    ) -> None:
        """Initialize the air comfort sensor entity."""
        super().__init__(coordinator)
        self._room_id = room_id
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.home_id}_{room_id}_{description.key}"

    @property
    def _air_comfort(self) -> TadoXRoomAirComfort | None:
        """Get the air comfort data for this room."""
        return self.coordinator.data.air_comfort.get(self._room_id)

    @property
    def _room(self) -> TadoXRoom | None:
        """Get the room data."""
        return self.coordinator.data.rooms.get(self._room_id)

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
    def native_value(self) -> Any:
        """Return the sensor value."""
        air_comfort = self._air_comfort
        if not air_comfort:
            return None
        return self.entity_description.value_fn(air_comfort)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()


class TadoXHolidaySensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Home-level holiday state and dates."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, kind: str):
        super().__init__(coordinator)
        self._kind = kind
        self._attr_unique_id = f"{coordinator.home_id}_holiday_{kind}"
        self._attr_translation_key = f"holiday_{kind}"
        self._attr_name = {"status": "Holiday Status", "start": "Holiday Start", "end": "Holiday End"}[kind]
        self._attr_icon = "mdi:beach" if kind == "status" else "mdi:calendar-clock"
        if kind == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["off", "scheduled", "active", "ended"]

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    @property
    def available(self) -> bool:
        return self.coordinator.holiday_mode_manager.data is not None

    @property
    def native_value(self):
        manager = self.coordinator.holiday_mode_manager
        if self._kind == "status":
            return manager.status
        from .holiday_mode import parse_time
        if not manager.data:
            return None
        value = parse_time(manager.data.get("startDate" if self._kind.startswith("start") else "endDate"))
        return dt_util.as_local(value).strftime("%d %b %Y, %H:%M") if value else None

    @property
    def extra_state_attributes(self):
        if self._kind in ("start", "end"):
            from .holiday_mode import parse_time
            data = self.coordinator.holiday_mode_manager.data or {}
            raw = data.get("startDate" if self._kind == "start" else "endDate")
            value = parse_time(raw)
            return {"utc_datetime": value.isoformat() if value else None} if value else None
        if self._kind != "status":
            return None
        data = self.coordinator.holiday_mode_manager.data
        if not data:
            return None
        return {"enabled": data.get("enabled"), "active": data.get("active"),
                "room_settings": data.get("roomSettings"), "hot_water_settings": data.get("hotWaterSettings")}


class PumpSensor(PumpEntity, SensorEntity):
    """Read-only settings, measurements, schedule and efficiency."""

    def __init__(self, coordinator, serial, key):
        super().__init__(coordinator, serial, key)
        if key in TEMPERATURES:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            if key == "hp_water_temperature":
                self._attr_state_class = SensorStateClass.MEASUREMENT
        elif key in PERCENTAGES:
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif key == "hp_water_next_change":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif key == "hp_feedback":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        elif key == "hp_space_mode":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = [*SPACE_MODES.values(), "other"]
        elif key in COP_KEYS:
            self._attr_suggested_display_precision = 2
            self._attr_icon = "mdi:chart-line"

    @property
    def native_value(self):
        return self.reading


class TadoXHeatPumpSensor(CoordinatorEntity[TadoXDataUpdateCoordinator], SensorEntity):
    """Two device entities share one home-level state read."""

    _attr_has_entity_name = True
    _modes = {"NONE": "idle", "HEATING": "heating", "COOLING": "cooling",
              "DOMESTIC_HOT_WATER": "hot_water"}

    def __init__(self, coordinator, serial, key):
        super().__init__(coordinator)
        self._serial = serial
        self._power = key == "heat_pump_power"
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.home_id}_{serial}_{key}"
        if self._power:
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_native_unit_of_measurement = "W"
        else:
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(self._modes.values())

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self._serial)})

    @property
    def available(self):
        c = self.coordinator
        d = c.data
        return bool(super().available and d and not d.rate_limited
                    and c.is_optional_polling_enabled("heat_pump")
                    and d.heat_pump_serial == self._serial
                    and d.heat_pump_observed is not None
                    and monotonic() - d.heat_pump_observed <= 2 * c._scan_interval * c.heat_pump_multiplier
                    and (d.heat_pump_power if self._power else d.heat_pump_mode) is not None)

    @property
    def native_value(self):
        data = self.coordinator.data
        return data.heat_pump_power if self._power else self._modes.get(data.heat_pump_mode)

    @callback
    def _check_age(self, now):
        if not self.available:
            self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_interval(self.hass, self._check_age, timedelta(seconds=30)))


class TadoXCoordinatorHealthSensor(SensorEntity):
    """Independent local watchdog, even when coordinator updates stop."""

    _attr_has_entity_name = True
    _attr_translation_key = "coordinator_health"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["initialising", "healthy", "healthy_with_warnings", "degraded", "stale", "error",
                     "rate_limited", "authentication_required"]
    _attr_icon = "mdi:heart-pulse"
    _attr_should_poll = False

    def __init__(self, coordinator):
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.home_id}_coordinator_health"
        self._previous_health = None

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, str(self.coordinator.home_id))})

    @property
    def native_value(self):
        return self.coordinator.health.state(self.coordinator._scan_interval)

    @property
    def extra_state_attributes(self):
        c = self.coordinator
        attrs = c.health.attributes(c._scan_interval)
        if c.data and (c.data.heat_pump_count or c.enable_heat_pump):
            attrs.update(heat_pump_count=c.data.heat_pump_count,
                         heat_pump_polling=c.is_optional_polling_enabled("heat_pump"),
                         heat_pump_multiplier=c.heat_pump_multiplier,
                         heat_pump_details_multiplier=c.heat_pump_details_multiplier,
                         heat_pump_details_polling=c.is_optional_polling_enabled("heat_pump_details"),
                         heat_pump_efficiency_supported=(c.data.pump_details.efficiency
                                                         if c.data.pump_details else None))
        return attrs

    @callback
    def _check_health(self, now=None):
        state = self.native_value
        if state != self._previous_health:
            if state == "healthy_with_warnings":
                # The endpoint suspension itself already issues its warning.
                _LOGGER.info("Coordinator health changed: home_id=%s state=%s previous=%s",
                             self.coordinator.home_id, state, self._previous_health)
            elif state not in ("healthy", "initialising"):
                _LOGGER.warning("Coordinator health changed: home_id=%s state=%s previous=%s",
                                self.coordinator.home_id, state, self._previous_health)
            elif self._previous_health not in (None, "healthy", "initialising"):
                _LOGGER.info("Coordinator recovered: home_id=%s state=%s", self.coordinator.home_id, state)
            self._previous_health = state
        self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.async_add_listener(self._check_health))
        self.async_on_remove(async_track_time_interval(
            self.hass, self._check_health, timedelta(seconds=30)))
        self._check_health()
