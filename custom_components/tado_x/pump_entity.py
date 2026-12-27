"""Shared CK04 entity identity, data freshness and device association."""
from datetime import timedelta
import time

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .heat_pump import COP_INTERVAL, COP_KEYS, DISABLED, fresh_details


class PumpEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, serial, key):
        super().__init__(coordinator)
        self.serial = serial
        self.key = key
        self._attr_translation_key = key
        self._attr_entity_registry_enabled_default = key not in DISABLED
        self._attr_unique_id = f"{coordinator.home_id}_{serial}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, serial)})

    @property
    def reading(self):
        c = self.coordinator
        details = fresh_details(c)
        if not details or self.serial != c.data.heat_pump_serial:
            return None
        if self.key in COP_KEYS:
            if (details.efficiency is True and c.pump_cop_at is not None
                    and time.monotonic() - c.pump_cop_at <= COP_INTERVAL * 2):
                return c.pump_cop.get(self.key)
            return None
        return details.values.get(self.key)

    @property
    def available(self):
        if not super().available:
            return False
        if self.key == "hp_controller_setting":
            details = fresh_details(self.coordinator)
            if details is None or self.serial != self.coordinator.data.heat_pump_serial:
                return False
            # A valid OFF report keeps the entity available with a null native
            # value (Unknown), so the power attribute remains visible.
            return (details.controller_temperature_inactive
                    or details.values.get(self.key) is not None)
        return self.reading is not None

    @property
    def extra_state_attributes(self):
        details = fresh_details(self.coordinator)
        if self.key == "hp_controller_setting" and not self.available:
            return None
        if details and self.serial == self.coordinator.data.heat_pump_serial:
            return details.attributes.get(self.key)
        return None

    @callback
    def _check_age(self, now):
        if not self.available:
            self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_interval(self.hass, self._check_age, timedelta(minutes=1)))
