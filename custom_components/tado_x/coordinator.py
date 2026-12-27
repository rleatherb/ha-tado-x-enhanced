"""DataUpdateCoordinator for Tado X."""
from __future__ import annotations

import asyncio
import math
import logging
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any, Callable

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .heat_pump import Details, parse_details
from .coordinator_health import CoordinatorHealth
from .api import TadoXApi, TadoXApiError, TadoXAuthError, TadoXRateLimitError
from .const import (
    DEFAULT_TIMER_DURATION_MINUTES,
    DEFAULT_SUPPLEMENTARY_POLL_MULTIPLIER,
    DOMAIN,
    SCAN_INTERVAL_AUTO_ASSIST,
    SCAN_INTERVAL_FREE_TIER,
    TERMINATION_TIMER,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)
_SWITCH_REFRESH_DELAY = 5.0


@dataclass
class TadoXDevice:
    """Representation of a Tado X device."""

    serial_number: str
    device_type: str
    firmware_version: str
    connection_state: str
    battery_state: str | None = None
    temperature_measured: float | None = None
    temperature_offset: float = 0.0
    mounting_state: str | None = None
    child_lock_enabled: bool = False
    supports_identify: bool = False
    room_id: int | None = None
    room_name: str | None = None
    control_mode: str | None = None
    therm_interface_type: str | None = None


def _device_code(value: Any) -> str | None:
    """Accept nonempty API codes without inferring settings from the model."""
    return value.strip() if isinstance(value, str) and value.strip() else None


@dataclass
class TadoXRoom:
    """Representation of a Tado X room."""

    room_id: int
    name: str
    current_temperature: float | None = None
    target_temperature: float | None = None
    humidity: float | None = None
    heating_power: int = 0
    power: str = "OFF"
    connection_state: str = "DISCONNECTED"
    manual_control_active: bool = False
    manual_control_remaining_seconds: int | None = None
    manual_control_type: str | None = None
    boost_mode: bool = False
    open_window_detected: bool = False
    open_window_ends_at: str | None = None
    next_schedule_change: str | None = None
    next_schedule_temperature: float | None = None
    next_schedule_power: str | None = None
    devices: list[TadoXDevice] = field(default_factory=list)
    # Running times data (heating duration today)
    running_time_today_seconds: int = 0


@dataclass
class TadoXRoomControlDefaults:
    """Default control settings for a room."""

    termination_type: str = TERMINATION_TIMER
    duration_minutes: int = DEFAULT_TIMER_DURATION_MINUTES


@dataclass
class TadoXWeather:
    """Representation of Tado weather data."""

    outdoor_temperature: float | None = None
    solar_intensity: float | None = None
    weather_state: str | None = None


@dataclass
class TadoXMobileDevice:
    """Representation of a Tado mobile device for geofencing."""

    device_id: int
    name: str
    device_metadata: dict = field(default_factory=dict)
    location: str | None = None  # "HOME", "AWAY", or None if location not available
    at_home: bool = False
    geofencing_enabled: bool = False


@dataclass
class TadoXRoomAirComfort:
    """Air comfort data for a room."""

    room_id: int
    freshness: str | None = None  # FRESH, FAIR, STALE
    comfort_level: str | None = None  # Based on temperature/humidity


@dataclass
class TadoXData:
    """Data from Tado X API."""

    home_id: int
    home_name: str
    rooms: dict[int, TadoXRoom] = field(default_factory=dict)
    devices: dict[str, TadoXDevice] = field(default_factory=dict)
    other_devices: list[TadoXDevice] = field(default_factory=list)
    presence: str | None = None  # HOME, AWAY, or None if not locked
    presence_locked: bool = False  # Whether presence is manually set
    api_calls_today: int = 0
    api_reset_time: datetime | None = None
    api_last_reset: datetime | None = None
    api_last_observed_at: datetime | None = None
    has_auto_assist: bool = False
    # Real values from Tado API response headers
    api_quota_limit: int | None = None  # From ratelimit-policy header (q=)
    api_quota_remaining: int | None = None  # From ratelimit header (r=)
    api_rolling_daily_usage: float | None = None  # Recent 60-minute rate projection
    # Weather data
    weather: TadoXWeather | None = None
    # Mobile devices for geofencing
    mobile_devices: dict[int, TadoXMobileDevice] = field(default_factory=dict)
    # Running times data (raw response for additional processing if needed)
    running_times: dict[str, Any] = field(default_factory=dict)
    # Air comfort data per room
    air_comfort: dict[int, TadoXRoomAirComfort] = field(default_factory=dict)
    # Rate limit status
    rate_limited: bool = False
    rate_limit_reset: datetime | None = None
    # Flow temperature optimization
    max_flow_temperature: int | None = None
    flow_temp_min: int | None = None
    flow_temp_max: int | None = None
    flow_temp_auto_adaptation: bool = False
    flow_temp_auto_value: int | None = None
    has_flow_temp_control: bool = False
    # Domestic hot water state (e.g., OFF, SCHEDULE_ON, SCHEDULE_OFF, BOOST)
    dhw_state: str | None = None
    dhw_setpoint: float | None = None
    dhw_setpoint_min: float | None = None
    dhw_setpoint_max: float | None = None
    dhw_relay_actions_unverified: bool = False
    dhw_boost_ends: str | None = None
    dhw_next_schedule_change: str | None = None
    pump_details: Details | None = None
    pump_details_at: float | None = None
    heat_pump_serial: str | None = None
    heat_pump_count: int = 0
    heat_pump_power: float | None = None
    heat_pump_mode: str | None = None
    heat_pump_observed: float | None = None


class TadoXDataUpdateCoordinator(DataUpdateCoordinator[TadoXData]):
    """Class to manage fetching Tado X data."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: TadoXApi,
        home_id: int,
        home_name: str,
        save_api_stats_callback: Callable[[], None] | None = None,
        scan_interval: int | None = None,
        enable_weather: bool = True,
        enable_mobile_devices: bool = True,
        enable_air_comfort: bool = True,
        enable_running_times: bool = True,
        enable_flow_temp: bool = True,
        enable_hot_water: bool = True,
        supplementary_poll_multiplier: int = DEFAULT_SUPPLEMENTARY_POLL_MULTIPLIER,
        enable_heat_pump: bool = False,
        heat_pump_multiplier: int = 1,
        heat_pump_details_multiplier: int = 5,
    ) -> None:
        """Initialize the coordinator."""
        # Determine scan interval based on subscription tier if not explicitly set
        if scan_interval is None:
            scan_interval = (
                SCAN_INTERVAL_AUTO_ASSIST if api.has_auto_assist
                else SCAN_INTERVAL_FREE_TIER
            )

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.health = CoordinatorHealth()
        self._switch_timer: asyncio.TimerHandle | None = None
        self._switch_flow_pending = False
        self._switch_refresh_closed = False
        self.api = api
        self.api._get_room_control_defaults = self.get_room_control_defaults
        self.parent_device_ids: dict[tuple[str, str], str] = {}
        self.home_id = home_id
        self.home_name = home_name
        self.api.home_id = home_id
        self._save_api_stats_callback = save_api_stats_callback
        self._scan_interval = scan_interval
        self.api.configure_quota_observation_interval(scan_interval)
        self.room_control_defaults: dict[int, TadoXRoomControlDefaults] = {}

        # Feature toggles for optional API calls
        self.enable_weather = enable_weather
        self.enable_mobile_devices = enable_mobile_devices
        self.enable_air_comfort = enable_air_comfort
        self.enable_running_times = enable_running_times
        self.enable_flow_temp = enable_flow_temp
        self.enable_hot_water = enable_hot_water
        self.enable_heat_pump = enable_heat_pump
        self.heat_pump_details_multiplier = heat_pump_details_multiplier
        self.pump_cop = {}
        self.pump_cop_at = None
        self.heat_pump_multiplier = heat_pump_multiplier
        self._pump_serial: str | None = None
        self.supplementary_poll_multiplier = supplementary_poll_multiplier
        self._supplementary_last_attempt: dict[str, float] = {}
        self._supplementary_last_success: dict[str, float] = {}
        self._running_times_attempt_date: str | None = None
        self._supplementary_cache: dict[str, Any] = {}
        # Session-local evidence, only for the specific read endpoints.
        self._capability_404_streak: dict[str, int] = {}
        self._capability_success: set[str] = set()
        self._capability_generation: dict[str, int] = {}

        _LOGGER.info(
            "Tado X coordinator initialized with %d second update interval (%s tier)",
            scan_interval,
            "Auto-Assist" if api.has_auto_assist else "Free"
        )
        _LOGGER.info(
            "Optional features - Weather: %s, Mobile devices: %s, Air comfort: %s, Running times: %s, Flow temp: %s, Hot water: %s",
            enable_weather, enable_mobile_devices, enable_air_comfort, enable_running_times, enable_flow_temp, enable_hot_water
        )

    def update_scan_interval(self, new_interval: int) -> None:
        """Update the scan interval dynamically."""
        self._scan_interval = new_interval
        self.api.configure_quota_observation_interval(new_interval)
        self.update_interval = timedelta(seconds=new_interval)
        _LOGGER.info("Scan interval updated to %d seconds", new_interval)

    def get_api_calls_per_update(self) -> int:
        """Calculate the number of API calls per update based on enabled features."""
        # Base calls: get_rooms, get_rooms_and_devices, get_home_state
        calls = 3
        if self.enable_weather:
            calls += 1
        if self.enable_mobile_devices:
            calls += 1
        if self.enable_air_comfort:
            calls += 1
        if self.enable_running_times:
            calls += 1
        if self.is_optional_polling_enabled("hot_water"):
            calls += 1
        if self.is_optional_polling_enabled("flow_temp"):
            calls += 1
        holiday_manager = getattr(self, "holiday_mode_manager", None)
        if holiday_manager is not None and holiday_manager.poll_enabled:
            calls += 1
        if self.is_optional_polling_enabled("heat_pump"):
            calls += 1
        if self.is_optional_polling_enabled("heat_pump_details"):
            calls += 1
        return calls

    def is_optional_polling_enabled(self, feature: str) -> bool:
        """Distinguish the configured preference from effective polling."""
        if feature == "heat_pump_details":
            return bool(getattr(self, "enable_heat_pump", False) and self._pump_serial
                        and feature not in self.health.suspended_optional_datasets)
        if feature == "heat_pump" and not getattr(self, "_pump_serial", None):
            return False
        return bool(getattr(self, "enable_" + feature, False)
                    and feature not in self.health.suspended_optional_datasets)

    def reset_optional_capability_probe(self, feature: str) -> None:
        """Reset suspension on an actual option toggle, never on a command."""
        if feature not in ("flow_temp", "hot_water", "heat_pump", "heat_pump_details"):
            return
        self._capability_generation[feature] = self._capability_generation.get(feature, 0) + 1
        self._capability_404_streak.pop(feature, None)
        self.health.suspended_optional_datasets.pop(feature, None)
        self.health.optional_errors.pop(feature, None)
        self.health.optional_error_details.pop(feature, None)
        self._supplementary_cache.pop(feature, None)
        self._supplementary_last_success.pop(feature, None)
        self.invalidate_supplementary(feature)
        # Positive evidence remains valid for the lifetime of this coordinator.

    def _capability_attempt_is_current(self, feature: str, generation: int) -> bool:
        """Ignore results of probes started before an option was changed."""
        return (self._capability_generation.get(feature, 0) == generation
                and self.is_optional_polling_enabled(feature))

    def _record_capability_success(self, feature: str, value: Any) -> None:
        """A successfully processed endpoint response prevents cold suspension."""
        self._capability_success.add(feature)
        self._capability_404_streak.pop(feature, None)
        self.mark_supplementary_success(feature, value)

    def _record_capability_failure(self, feature: str, err: Exception) -> None:
        """Suspend only after two consecutive cold 404s from the named GET."""
        if (feature in ("flow_temp", "hot_water", "heat_pump", "heat_pump_details")
                and feature not in self._capability_success
                and isinstance(err, TadoXApiError)
                and getattr(err, "status_code", None) == 404
                and getattr(err, "category", None) == "not_found"):
            failures = self._capability_404_streak.get(feature, 0) + 1
            self._capability_404_streak[feature] = failures
            if failures >= 2:
                self.health.suspended_optional_datasets[feature] = {
                    "reason": "endpoint_unavailable", "http_status": 404,
                }
                self.health.optional_errors.pop(feature, None)
                self.health.optional_error_details.pop(feature, None)
                self._supplementary_cache.pop(feature, None)
                self._supplementary_last_success.pop(feature, None)
                label = {"flow_temp": "Flow Temperature", "hot_water": "Hot Water",
                         "heat_pump": "Heat Pump", "heat_pump_details": "Heat Pump Details"}[feature]
                _LOGGER.warning(
                    "home_id=%s: %s is enabled but appears unavailable on this heating system "
                    "(HTTP 404). Polling for %s suspended until reload or re-enablement.",
                    self.home_id, label, label,
                )
                return
        else:
            self._capability_404_streak.pop(feature, None)
        self.record_optional_failure(feature, err)

    def should_refresh_supplementary(self, feature: str) -> bool:
        """Return whether a supplementary API dataset is due for refresh."""
        multiplier = self.heat_pump_multiplier if feature == "heat_pump" else self.supplementary_poll_multiplier
        if feature == "heat_pump_details":
            multiplier = self.heat_pump_details_multiplier
        if multiplier == 1:
            return True
        from time import monotonic
        last = self._supplementary_last_attempt.get(feature)
        return last is None or monotonic() - last >= self._scan_interval * multiplier - min(1.0, self._scan_interval * 0.02)

    def mark_supplementary_attempt(self, feature: str) -> None:
        """Start the next polling interval even if this request fails."""
        from time import monotonic
        self._supplementary_last_attempt[feature] = monotonic()

    def mark_supplementary_success(self, feature: str, value: Any) -> None:
        """Cache successful data for reuse between reduced-frequency polls."""
        from time import monotonic
        self.health.optional_errors.pop(feature, None)
        self.health.optional_error_details.pop(feature, None)
        self._supplementary_cache[feature] = value
        self._supplementary_last_success[feature] = monotonic()

    def record_optional_failure(self, feature: str, err: Exception) -> None:
        """Keep previous optional data and report failures without raw payloads."""
        error_type = type(err).__name__
        # Structured diagnostic fields are assigned by the API client; never
        # include exception messages, URLs, or server response bodies here.
        if isinstance(err, TadoXApiError):
            category = getattr(err, "category", "api_error")
            status = getattr(err, "status_code", None)
        else:
            # Parsing/processing errors need investigation; they do not
            # establish that the endpoint or capability is unsupported.
            category = "processing_error"
            status = None
        details = {"category": category, "http_status": status}
        if (self.health.optional_errors.get(feature) != error_type
                or self.health.optional_error_details.get(feature) != details):
            _LOGGER.warning("Optional dataset failed: home_id=%s dataset=%s error=%s category=%s http_status=%s",
                            self.home_id, feature, error_type, details["category"], details["http_status"])
        self.health.optional_errors[feature] = error_type
        self.health.optional_error_details[feature] = details

    def update_supplementary_settings(self, multiplier: int) -> None:
        """Apply a new multiplier, resetting due timestamps when it changes."""
        if self.supplementary_poll_multiplier != multiplier:
            for feature in tuple(self._supplementary_last_attempt):
                if feature not in ("heat_pump", "heat_pump_details"):
                    self.invalidate_supplementary(feature)
        self.supplementary_poll_multiplier = multiplier

    async def _read_pump_details(self, data: TadoXData) -> None:
        feature = "heat_pump_details"
        if not self.is_optional_polling_enabled(feature):
            return
        device = data.devices.get(data.heat_pump_serial)
        if not device or device.connection_state != "CONNECTED":
            self._supplementary_cache.pop(feature, None)
            self.invalidate_supplementary(feature)
            return
        generation = self._capability_generation.get(feature, 0)
        if self.should_refresh_supplementary(feature):
            self.mark_supplementary_attempt(feature)
            try:
                async with asyncio.timeout(8):
                    raw = await self.api.get_heat_pump_details()
                if not self._capability_attempt_is_current(feature, generation):
                    return
                self._record_capability_success(feature, parse_details(raw))
            except (TadoXAuthError, TadoXRateLimitError):
                self._capability_404_streak.pop(feature, None)
                raise
            except Exception as err:
                if self._capability_attempt_is_current(feature, generation):
                    self._supplementary_cache.pop(feature, None)
                    self._record_capability_failure(feature, err)
                return
        data.pump_details = self._supplementary_cache.get(feature)
        data.pump_details_at = self._supplementary_last_success.get(feature)

    async def _read_heat_pump(self, data: TadoXData) -> None:
        """Never associate one home response with two devices or reuse a failed sample."""
        feature = "heat_pump"
        pumps = [d for d in data.devices.values() if d.device_type == "CK04"]
        data.heat_pump_count = len(pumps)
        pump = pumps[0] if len(pumps) == 1 else None
        serial = (pump.serial_number or None) if pump else None
        data.heat_pump_serial = serial
        if serial != self._pump_serial:
            self.reset_optional_capability_probe(feature)
            self._capability_success.discard(feature)
            self.reset_optional_capability_probe("heat_pump_details")
            self._capability_success.discard("heat_pump_details")
            self._pump_serial = serial
        if pump is None or not self.is_optional_polling_enabled(feature):
            return
        if pump.connection_state != "CONNECTED":
            self._supplementary_cache.pop(feature, None)
            self.invalidate_supplementary(feature)
            return
        generation = self._capability_generation.get(feature, 0)
        if self.should_refresh_supplementary(feature):
            self.mark_supplementary_attempt(feature)
            try:
                raw = await self.api.get_heat_pump_state()
                if not self._capability_attempt_is_current(feature, generation):
                    return
                connection = raw.get("connectionState")
                power = raw.get("currentElectricityConsumptionInWatts")
                mode = raw.get("operationState")
                if type(power) not in (int, float) or not math.isfinite(power) or power < 0:
                    power = None
                if not isinstance(mode, str) or not mode:
                    mode = None
                if connection == "DISCONNECTED":
                    power = mode = None
                elif connection != "CONNECTED" or (power is None and mode is None):
                    raise TadoXApiError("Invalid heat pump state", category="invalid_response")
                self._record_capability_success(feature, (power, mode))
            except (asyncio.CancelledError, TadoXAuthError, TadoXRateLimitError):
                self._capability_404_streak.pop(feature, None)
                raise
            except Exception as err:
                if self._capability_attempt_is_current(feature, generation):
                    self._supplementary_cache.pop(feature, None)
                    self._record_capability_failure(feature, err)
                return
        sample = self._supplementary_cache.get(feature)
        if sample is not None:
            data.heat_pump_power, data.heat_pump_mode = sample
            data.heat_pump_observed = self._supplementary_last_success[feature]

    def acknowledge_flow_auto_adaptation(self, enabled: bool) -> None:
        """Keep acknowledged state across a failed optional read without marking it fresh."""
        if not (self.data and self.data.has_flow_temp_control
                and self.is_optional_polling_enabled("flow_temp")):
            return
        self.data.flow_temp_auto_adaptation = enabled
        cached = self._supplementary_cache.get("flow_temp")
        if cached:
            self._supplementary_cache["flow_temp"] = {
                **cached,
                "autoAdaptation": {**(cached.get("autoAdaptation") or {}), "enabled": enabled},
            }
        # Invalidate at dispatch so an intervening poll cannot consume the request.
        self._switch_flow_pending = True
        self.async_update_listeners()

    def invalidate_supplementary(self, feature: str) -> None:
        """Ensure the next coordinator refresh fetches a changed setting."""
        self._supplementary_last_attempt.pop(feature, None)

    def get_room_control_defaults(self, room_id: int) -> TadoXRoomControlDefaults:
        """Return per-room control defaults, creating them if missing."""
        defaults = self.room_control_defaults.get(room_id)
        if defaults is None:
            defaults = TadoXRoomControlDefaults()
            self.room_control_defaults[room_id] = defaults
        return defaults

    def set_room_control_defaults(
        self,
        room_id: int,
        *,
        termination_type: str | None = None,
        duration_minutes: int | None = None,
    ) -> None:
        """Update per-room control defaults."""
        defaults = self.get_room_control_defaults(room_id)

        if termination_type is not None:
            defaults.termination_type = termination_type
        if duration_minutes is not None:
            defaults.duration_minutes = duration_minutes

    def schedule_switch_refresh(self) -> None:
        """Share one delayed confirmation across acknowledged switches in this home."""
        if self._switch_refresh_closed:
            return
        if self._switch_timer is not None:
            self._switch_timer.cancel()
        self._switch_timer = self.hass.loop.call_later(
            _SWITCH_REFRESH_DELAY, self._dispatch_switch_refresh
        )

    def _dispatch_switch_refresh(self) -> None:
        """Start the usual monitored refresh without blocking the switch service."""
        self._switch_timer = None
        if self._switch_refresh_closed:
            return
        if self._switch_flow_pending:
            self._switch_flow_pending = False
            if self.is_optional_polling_enabled("flow_temp"):
                self.invalidate_supplementary("flow_temp")
        self.hass.async_create_task(self.async_request_command_refresh())

    def stop_switch_refresh(self) -> None:
        """Discard pending confirmation and ignore late acknowledgements on unload."""
        self._switch_refresh_closed = True
        self._switch_flow_pending = False
        if self._switch_timer is not None:
            self._switch_timer.cancel()
            self._switch_timer = None

    async def async_request_command_refresh(self) -> None:
        """Observe an existing post-command refresh without forcing extra polling."""
        sequence = self.health.request_command_refresh()
        _LOGGER.debug("Command refresh requested: home_id=%s sequence=%s", self.home_id, sequence)
        try:
            await self.async_request_refresh()
        except asyncio.CancelledError:
            raise
        except Exception as err:
            self.health.command_request_failed(sequence)
            _LOGGER.warning("Command succeeded but refresh request failed: home_id=%s error=%s",
                            self.home_id, type(err).__name__)

    async def _async_update_data(self) -> TadoXData:
        """Instrument actual fetch attempts, not debounced refresh requests."""
        for feature in list(self.health.optional_errors):
            enabled = (getattr(getattr(self, "holiday_mode_manager", None), "poll_enabled", False)
                       if feature == "holiday_mode" else getattr(self, "enable_" + feature, True))
            if not enabled:
                self.health.optional_errors.pop(feature, None)
                self.health.optional_error_details.pop(feature, None)
        self.health.begin()
        command_was_pending = self.health.command_pending
        _LOGGER.debug("Coordinator refresh started: home_id=%s", self.home_id)
        try:
            data = await self._async_fetch_data()
        except asyncio.CancelledError:
            self.health.finish("cancelled")
            raise
        except ConfigEntryAuthFailed:
            self.health.finish("authentication_required", "ConfigEntryAuthFailed")
            raise
        except Exception as err:
            self.health.finish("error", type(err.__cause__ or err).__name__)
            raise
        else:
            self.health.finish("rate_limited" if data.rate_limited else "success",
                               "TadoXRateLimitError" if data.rate_limited else None)
            if not data.rate_limited and _LOGGER.isEnabledFor(logging.DEBUG):
                for room in data.rooms.values():
                    _LOGGER.debug("Coordinator room snapshot: home_id=%s room_id=%s temperature=%s target=%s demand=%s",
                                  self.home_id, room.room_id, room.current_temperature,
                                  room.target_temperature, room.heating_power)
            return data
        finally:
            if command_was_pending and not self.health.command_pending:
                outcome = self.health.command_outcome
                log = _LOGGER.debug if outcome == "success" else _LOGGER.warning
                log("Post-command refresh completed: home_id=%s outcome=%s",
                    self.home_id, outcome)
            _LOGGER.debug("Coordinator refresh completed: home_id=%s outcome=%s duration=%s",
                          self.home_id, self.health.outcome, self.health.duration)

    async def _async_fetch_data(self) -> TadoXData:
        """Fetch data from Tado X API."""
        try:
            # Get rooms with current state (required)
            rooms_data = await self.api.get_rooms()

            # Get rooms with devices (required)
            rooms_devices_data = await self.api.get_rooms_and_devices()

            home_state = await self.api.get_home_state()
            presence = home_state.get("presence")
            presence_locked = home_state.get("presenceLocked", False)

            # Get domestic hot water state (optional)
            dhw_state = None
            dhw_setpoint = None
            dhw_setpoint_min = None
            dhw_setpoint_max = None
            dhw_boost_ends = None
            dhw_next_schedule_change = None
            dhw_generation = self._capability_generation.get("hot_water", 0)
            if self.is_optional_polling_enabled("hot_water"):
                try:
                    _LOGGER.debug("Main optional API request: hot_water (home_id=%s)", self.home_id)
                    dhw_state_response = await self.api.get_domestic_hot_water_state()
                    if self._capability_attempt_is_current("hot_water", dhw_generation):
                        dhw_state = dhw_state_response.get("state")
                        constraints = dhw_state_response.get("setpointConstraints")
                        if isinstance(constraints, dict):
                            raw_values = (
                                dhw_state_response.get("setpoint"),
                                constraints.get("min"),
                                constraints.get("max"),
                            )
                            if all(
                                isinstance(value, (int, float))
                                and not isinstance(value, bool)
                                and math.isfinite(value)
                                for value in raw_values
                            ):
                                current, minimum, maximum = map(float, raw_values)
                                if minimum <= current <= maximum:
                                    dhw_setpoint = current
                                    dhw_setpoint_min = minimum
                                    dhw_setpoint_max = maximum
                        if dhw_state == "BOOST":
                            dhw_boost_ends = dhw_state_response.get("nextStateChange")
                        elif dhw_state in ("SCHEDULE_ON", "SCHEDULE_OFF"):
                            dhw_next_schedule_change = dhw_state_response.get("nextStateChange")
                        self._record_capability_success("hot_water", (
                            dhw_state, dhw_boost_ends, dhw_next_schedule_change,
                            dhw_setpoint, dhw_setpoint_min, dhw_setpoint_max,
                        ))
                except (asyncio.CancelledError, TadoXAuthError, TadoXRateLimitError):
                    if self._capability_attempt_is_current("hot_water", dhw_generation):
                        self._capability_404_streak.pop("hot_water", None)
                    raise
                except Exception as err:
                    if self._capability_attempt_is_current("hot_water", dhw_generation):
                        self._record_capability_failure("hot_water", err)
                dhw_state, dhw_boost_ends, dhw_next_schedule_change, dhw_setpoint, dhw_setpoint_min, dhw_setpoint_max = self._supplementary_cache.get("hot_water", (None, None, None, None, None, None))

            # Get weather data (optional)
            weather = None
            if self.enable_weather and not self.should_refresh_supplementary("weather"):
                weather = self._supplementary_cache.get("weather")
            elif self.enable_weather:
                self.mark_supplementary_attempt("weather")
                _LOGGER.debug("Supplementary API request: weather (home_id=%s)", self.home_id)
                try:
                    weather_data = await self.api.get_weather()
                    outdoor_temp_data = weather_data.get("outsideTemperature") or {}
                    solar_data = weather_data.get("solarIntensity") or {}
                    weather_state_data = weather_data.get("weatherState") or {}

                    weather = TadoXWeather(
                        outdoor_temperature=outdoor_temp_data.get("celsius"),
                        solar_intensity=solar_data.get("percentage"),
                        weather_state=weather_state_data.get("value"),
                    )
                    self.mark_supplementary_success("weather", weather)
                except (TadoXAuthError, TadoXRateLimitError):
                    raise
                except Exception as err:
                    self.record_optional_failure("weather", err)
                    weather = self._supplementary_cache.get("weather")


            # Process the data
            data = TadoXData(
                home_id=self.home_id,
                home_name=self.home_name,
                presence=presence,
                presence_locked=presence_locked,
                weather=weather,
                dhw_state=dhw_state,
                dhw_setpoint=dhw_setpoint,
                dhw_setpoint_min=dhw_setpoint_min,
                dhw_setpoint_max=dhw_setpoint_max,
                dhw_boost_ends=dhw_boost_ends,
                dhw_next_schedule_change=dhw_next_schedule_change,
            )

            # This is a conservative heuristic, not proof of absent relay hardware.
            # Evaluate independently for each configured home.
            data.dhw_relay_actions_unverified = (
                data.dhw_setpoint is not None
                and any(
                    isinstance(device, dict)
                    and device.get("thermInterfaceType") == "OPENTHERM"
                    for device in (rooms_devices_data.get("otherDevices") or [])
                )
            )

            # Process rooms, devices and Tado manual-control defaults
            rooms_info = rooms_devices_data.get("rooms", [])
            room_devices_map: dict[int, list[dict]] = {}

            for room_info in rooms_info:
                room_id = room_info.get("roomId")
                if not room_id:
                    continue

                room_devices_map[room_id] = room_info.get("devices", [])

                # Read the Manual Control defaults configured in the Tado app.
                manual_control_default = (
                    room_info.get("deviceManualControlTermination") or {}
                )

                termination_type = manual_control_default.get("type")
                duration_seconds = manual_control_default.get("durationInSeconds")

                if termination_type is not None:
                    self.set_room_control_defaults(
                        room_id,
                        termination_type=termination_type,
                    )

                if duration_seconds is not None:
                    self.set_room_control_defaults(
                        room_id,
                        duration_minutes=int(duration_seconds / 60),
                    )
 
            # Process room states
            for room_data in rooms_data:
                room_id = room_data.get("id")
                if not room_id:
                    continue

                # Debug: log raw room data for power/setting analysis
                setting = room_data.get("setting") or {}
                _LOGGER.debug(
                    "Room %s (%s) - setting: %s, manualControl: %s",
                    room_id,
                    room_data.get("name"),
                    setting,
                    room_data.get("manualControlTermination"),
                )

                # Get sensor data (use 'or {}' to handle None values)
                sensor_data = room_data.get("sensorDataPoints") or {}
                inside_temp = sensor_data.get("insideTemperature") or {}
                humidity_data = sensor_data.get("humidity") or {}

                # Get setting (use 'or {}' to handle None values)
                setting = room_data.get("setting") or {}
                target_temp = setting.get("temperature") or {}

                # Get manual control info
                manual_control = room_data.get("manualControlTermination")
                manual_active = manual_control is not None
                manual_remaining = None
                manual_type = None
                if manual_control:
                    manual_remaining = manual_control.get("remainingTimeInSeconds")
                    manual_type = manual_control.get("type")

                # Get next schedule change (use 'or {}' to handle None values)
                next_change = room_data.get("nextScheduleChange") or {}
                next_change_time = next_change.get("start")
                next_change_setting = next_change.get("setting") or {}
                next_change_temp_obj = next_change_setting.get("temperature") or {}
                next_change_temp = next_change_temp_obj.get("value")
                next_change_power = next_change_setting.get("power")

                # Get heating power and connection (use 'or {}' to handle None values)
                heating_power_data = room_data.get("heatingPower") or {}
                connection_data = room_data.get("connection") or {}

                room = TadoXRoom(
                    room_id=room_id,
                    name=room_data.get("name", f"Room {room_id}"),
                    current_temperature=inside_temp.get("value"),
                    target_temperature=target_temp.get("value"),
                    humidity=humidity_data.get("percentage"),
                    heating_power=heating_power_data.get("percentage", 0),
                    power=setting.get("power", "OFF"),
                    connection_state=connection_data.get("state", "DISCONNECTED"),
                    manual_control_active=manual_active,
                    manual_control_remaining_seconds=manual_remaining,
                    manual_control_type=manual_type,
                    boost_mode=room_data.get("boostMode") is not None,
                    open_window_detected=room_data.get("openWindow") is not None,
                    open_window_ends_at=(room_data.get("openWindow") or {}).get("projectedExpiry"),
                    next_schedule_change=next_change_time,
                    next_schedule_temperature=next_change_temp,
                    next_schedule_power=next_change_power,
                )

                # Add devices for this room
                for device_data in room_devices_map.get(room_id, []):
                    device_connection = device_data.get("connection") or {}
                    device = TadoXDevice(
                        serial_number=device_data.get("serialNumber", ""),
                        device_type=device_data.get("type", ""),
                        firmware_version=device_data.get("firmwareVersion", ""),
                        connection_state=device_connection.get("state", "DISCONNECTED"),
                        battery_state=device_data.get("batteryState"),
                        temperature_measured=device_data.get("temperatureAsMeasured"),
                        temperature_offset=device_data.get("temperatureOffset", 0.0),
                        mounting_state=device_data.get("mountingState"),
                        child_lock_enabled=device_data.get("childLockEnabled", False),
                        supports_identify=device_data.get("supportsIdentify") is True,
                        control_mode=_device_code(device_data.get("controlMode")),
                        therm_interface_type=_device_code(device_data.get("thermInterfaceType")),
                        room_id=room_id,
                        room_name=room.name,
                    )
                    room.devices.append(device)
                    data.devices[device.serial_number] = device

                data.rooms[room_id] = room

            # Only use an explicit association with an existing room in this home.
            for device_data in rooms_devices_data.get("otherDevices") or []:
                other_device_connection = device_data.get("connection") or {}
                room_ref = device_data.get("roomId")
                # Reject malformed containers and booleans (True equals room 1).
                parent_room = data.rooms.get(room_ref) if type(room_ref) in (int, str) else None

                device = TadoXDevice(
                    serial_number=device_data.get("serialNumber", ""),
                    device_type=device_data.get("type", ""),
                    firmware_version=device_data.get("firmwareVersion", ""),
                    connection_state=other_device_connection.get("state", "DISCONNECTED"),
                    supports_identify=device_data.get("supportsIdentify") is True,
                    control_mode=_device_code(device_data.get("controlMode")),
                    therm_interface_type=_device_code(device_data.get("thermInterfaceType")),
                    room_id=parent_room.room_id if parent_room else None,
                    room_name=parent_room.name if parent_room else None,
                )

                if parent_room:
                    parent_room.devices.append(device)

                data.other_devices.append(device)
                data.devices[device.serial_number] = device

            # Process mobile devices atomically before replacing the cache.
            if self.enable_mobile_devices:
                try:
                    mobile_devices_data = await self.api.get_mobile_devices()
                    mobile_devices = {}
                    for mobile_data in mobile_devices_data:
                        device_id = mobile_data.get("id")
                        if not device_id:
                            continue

                        # Get location info
                        location_data = mobile_data.get("location") or {}
                        settings_data = mobile_data.get("settings") or {}
                        geo_tracking = settings_data.get("geoTrackingEnabled", False)

                        # Determine if at home based on location
                        at_home = location_data.get("atHome", False)
                        location_state = "HOME" if at_home else "AWAY" if location_data else None

                        mobile_device = TadoXMobileDevice(
                            device_id=device_id,
                            name=mobile_data.get("name", f"Mobile {device_id}"),
                            device_metadata=mobile_data.get("deviceMetadata", {}),
                            location=location_state,
                            at_home=at_home,
                            geofencing_enabled=geo_tracking,
                        )
                        mobile_devices[device_id] = mobile_device
                    self.mark_supplementary_success("mobile_devices", mobile_devices)
                except (TadoXAuthError, TadoXRateLimitError):
                    raise
                except Exception as err:
                    self.record_optional_failure("mobile_devices", err)
                data.mobile_devices = dict(self._supplementary_cache.get("mobile_devices", {}))

            # Fetch running times (or reuse the latest same-day snapshot).
            if self.enable_running_times:
                today = date.today().isoformat()
                cached = self._supplementary_cache.get("running_times")
                # Make one first attempt for each new date, even if the
                # previous day's poll was recent. Failed attempts on that
                # date respect the usual interval, even without a cache.
                if (self._running_times_attempt_date != today
                        or self.should_refresh_supplementary("running_times")):
                    self._running_times_attempt_date = today
                    self.mark_supplementary_attempt("running_times")
                    try:
                        _LOGGER.debug("Supplementary API request: running_times (home_id=%s)", self.home_id)
                        running_times_data = await self.api.get_running_times(today, today)
                        for entry in running_times_data.get("runningTimes", []):
                            for zone in entry.get("zones", []):
                                hash(zone.get("id"))
                                zone.get("runningTimeInSeconds", 0)
                        self.mark_supplementary_success("running_times", (today, running_times_data))
                    except (TadoXAuthError, TadoXRateLimitError):
                        raise
                    except Exception as err:
                        self.record_optional_failure("running_times", err)
                        running_times_data = cached[1] if cached and cached[0] == today else {}
                else:
                    running_times_data = cached[1] if cached and cached[0] == today else {}
                data.running_times = running_times_data
                for rt_entry in running_times_data.get("runningTimes", []):
                    for zone_data in rt_entry.get("zones", []):
                        zone_id = zone_data.get("id")
                        if zone_id in data.rooms:
                            data.rooms[zone_id].running_time_today_seconds = zone_data.get("runningTimeInSeconds", 0)

            # Fetch air comfort, preserving the last successful snapshot.
            if self.enable_air_comfort:
                if self.should_refresh_supplementary("air_comfort"):
                    self.mark_supplementary_attempt("air_comfort")
                    try:
                        _LOGGER.debug("Supplementary API request: air_comfort (home_id=%s)", self.home_id)
                        air_comfort_data = await self.api.get_air_comfort()
                        comfort = {}
                        for comfort_entry in air_comfort_data.get("comfort", []):
                            room_id = comfort_entry.get("roomId")
                            if room_id:
                                comfort[room_id] = TadoXRoomAirComfort(
                                    room_id=room_id,
                                    freshness=comfort_entry.get("humidityLevel"),
                                    comfort_level=comfort_entry.get("temperatureLevel"),
                                )
                        self.mark_supplementary_success("air_comfort", comfort)
                    except (TadoXAuthError, TadoXRateLimitError):
                        raise
                    except Exception as err:
                        self.record_optional_failure("air_comfort", err)
                data.air_comfort = dict(self._supplementary_cache.get("air_comfort", {}))

            # Flow-temperature configuration is cached between supplementary polls.
            flow_generation = self._capability_generation.get("flow_temp", 0)
            if self.is_optional_polling_enabled("flow_temp"):
                if self.should_refresh_supplementary("flow_temp"):
                    self.mark_supplementary_attempt("flow_temp")
                    try:
                        _LOGGER.debug("Supplementary API request: flow_temp (home_id=%s)", self.home_id)
                        flow_data = await self.api.get_flow_temperature_optimization()
                        if self._capability_attempt_is_current("flow_temp", flow_generation):
                            for key in ("maxFlowTemperatureConstraints", "autoAdaptation"):
                                if not isinstance(flow_data.get(key) or {}, dict):
                                    raise TadoXApiError("Unexpected flow temperature response structure", category="invalid_response")
                            self._record_capability_success("flow_temp", flow_data)
                    except (asyncio.CancelledError, TadoXAuthError, TadoXRateLimitError):
                        if self._capability_attempt_is_current("flow_temp", flow_generation):
                            self._capability_404_streak.pop("flow_temp", None)
                        raise
                    except Exception as err:
                        if self._capability_attempt_is_current("flow_temp", flow_generation):
                            self._record_capability_failure("flow_temp", err)
                flow_data = self._supplementary_cache.get("flow_temp")
                if flow_data:
                    data.has_flow_temp_control = True
                    data.max_flow_temperature = flow_data.get("maxFlowTemperature")
                    constraints = flow_data.get("maxFlowTemperatureConstraints") or {}
                    data.flow_temp_min = constraints.get("min")
                    data.flow_temp_max = constraints.get("max")
                    auto_adapt = flow_data.get("autoAdaptation") or {}
                    data.flow_temp_auto_adaptation = auto_adapt.get("enabled", False)
                    data.flow_temp_auto_value = auto_adapt.get("maxFlowTemperature")

            # Holiday Mode uses the same supplementary cadence but remains a
            # separate manager for manual refreshes and boundary callbacks.
            holiday_manager = getattr(self, "holiday_mode_manager", None)
            if holiday_manager is not None and holiday_manager.poll_enabled:
                if self.should_refresh_supplementary("holiday_mode"):
                    self.mark_supplementary_attempt("holiday_mode")
                    try:
                        _LOGGER.debug("Supplementary API request: holiday_mode (home_id=%s)", self.home_id)
                        await holiday_manager.refresh(notify=False, source="periodic")
                        self.mark_supplementary_success("holiday_mode", holiday_manager.data)
                    except (TadoXAuthError, TadoXRateLimitError):
                        raise
                    except Exception as err:
                        self.record_optional_failure("holiday_mode", err)

            await self._read_heat_pump(data)
            generation = self._capability_generation.get("heat_pump", 0)
            await self._read_pump_details(data)
            if not self._capability_attempt_is_current("heat_pump", generation):
                data.heat_pump_mode = data.heat_pump_power = data.heat_pump_observed = None

            # A later awaited request may have allowed a configuration change
            # after we processed either water dataset. Do not republish an
            # obsolete snapshot following an option reset.
            if not self._capability_attempt_is_current("hot_water", dhw_generation):
                data.dhw_state = data.dhw_boost_ends = data.dhw_next_schedule_change = None
                data.dhw_setpoint = data.dhw_setpoint_min = data.dhw_setpoint_max = None
                data.dhw_relay_actions_unverified = False
            if not self._capability_attempt_is_current("flow_temp", flow_generation):
                data.has_flow_temp_control = False
                data.max_flow_temperature = data.flow_temp_min = data.flow_temp_max = None
                data.flow_temp_auto_adaptation = False
                data.flow_temp_auto_value = None

            # Populate API stats (prefer real values from headers when available)
            data.api_calls_today = self.api.api_calls_today
            data.api_reset_time = self.api.api_reset_time
            data.api_last_reset = self.api.api_last_reset
            data.api_last_observed_at = self.api.api_last_observed_at
            data.has_auto_assist = self.api.has_auto_assist
            data.api_quota_limit = self.api.api_quota_limit
            data.api_quota_remaining = self.api.api_quota_remaining
            data.api_rolling_daily_usage = self.api.api_rolling_daily_usage

            # Save API stats for persistence
            if self._save_api_stats_callback:
                self._save_api_stats_callback()

            return data

        except TadoXRateLimitError as err:
            # Handle rate limit gracefully - return previous data with rate_limited flag
            _LOGGER.warning(
                "Rate limit hit for home %s. Using cached data; reported reset: %s.",
                self.home_id,
                err.reset_time,
            )
            if self.data:
                # Return previous data with rate_limited flag set
                return replace(self.data, rate_limited=True, rate_limit_reset=err.reset_time)
            # No previous data - create minimal data with rate limited status
            return TadoXData(
                home_id=self.home_id,
                home_name=self.home_name,
                rate_limited=True,
                rate_limit_reset=err.reset_time,
            )
        except TadoXAuthError as err:
            # Trigger reauthentication flow instead of just failing
            # This will prompt the user to re-authenticate via the UI
            raise ConfigEntryAuthFailed(
                f"Authentication failed: {err}. Please re-authenticate."
            ) from err
        except TadoXApiError as err:
            raise UpdateFailed(f"API error: {err}") from err
        except Exception as err:
            _LOGGER.exception("Unexpected error fetching Tado X data")
            raise UpdateFailed(f"Unexpected error: {err}") from err
