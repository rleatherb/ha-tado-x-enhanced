"""Translate optional CK04 data without retaining raw responses."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import re
import time

COP_INTERVAL = 6 * 3600
COP_KEYS = ("hp_heating_cop", "hp_water_cop")
TEMPERATURES = {
    "hp_water_temperature", "hp_water_schedule", "hp_water_next_temperature",
    "hp_heating_schedule", "hp_controller_setting",
}
PERCENTAGES = {"hp_water_activity", "hp_heating_activity"}
BINARY = {
    "hp_boost", "hp_loaded", "hp_manual_off", "hp_standby", "hp_overlay", "hp_load_shift",
}
DISABLED = {"hp_manual_off", "hp_feedback", "hp_overlay"}
SPACE_MODES = {"HEATING": "heating", "COOLING": "cooling", "OFF": "off",
               "HEATING_AND_COOLING": "heating_and_cooling", "NONE": "none"}


@dataclass
class Details:
    efficiency: bool | None
    values: dict = field(default_factory=dict)
    attributes: dict = field(default_factory=dict)
    controller_temperature_inactive: bool = False


def obj(value):
    return value if isinstance(value, dict) else {}


def number(value, low=-100, high=200):
    if isinstance(value, str) and re.fullmatch(r"-?\d{1,4}(?:\.\d{1,12})?", value):
        value = float(value)
    if type(value) in (int, float) and low <= value <= high and math.isfinite(value):
        return value
    return None


def code(value):
    return value if isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", value) else None


def instant(value):
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value)
            if dt.tzinfo:
                return dt.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            pass
    return None


def termination(value):
    return code(value) or instant(value) or code(obj(value).get("type"))


def parse_details(raw):
    if raw.get("type") != "HEAT_PUMP" or obj(raw.get("connection")).get("state") != "CONNECTED":
        raise ValueError("Missing connected heat pump")
    efficiency = raw.get("supportsCalculatingEnergyEfficiency")
    details = Details(efficiency if isinstance(efficiency, bool) else None)
    values = details.values

    def add(key, value, **attrs):
        values[key] = value
        details.attributes[key] = {k: v for k, v in attrs.items() if v is not None}

    def block(key, block):
        point = obj(block)
        item = obj(point.get("setpointValue"))
        kind = code(item.get("valueType"))
        add(key, number(item.get("value")) if kind == "TEMPERATURE_C" else None,
            setpoint_type=code(point.get("setpointType")), value_type=kind)

    def flag(source, name, key, **attrs):
        value = source.get(name)
        if isinstance(value, bool):
            add(key, value, **attrs)

    water = obj(raw.get("domesticHotWater"))
    if water.get("available") is True:
        add("hp_water_temperature", number(water.get("currentTemperatureInCelsius")))
        block("hp_water_schedule", water.get("currentBlockSetpoint"))
        block("hp_water_next_temperature", water.get("nextBlockSetpoint"))
        add("hp_water_next_change", instant(water.get("nextBlockStartTime")))
        add("hp_water_activity", number(water.get("heatingActivityInPercent"), 0, 100))
        flag(water, "boostActive", "hp_boost")
        flag(water, "tankIsFullyLoaded", "hp_loaded")
        flag(water, "manualOffActive", "hp_manual_off")

    heat = obj(raw.get("heating"))
    if heat.get("available") is True:
        add("hp_heating_activity", number(heat.get("heatingActivityInPercent"), 0, 100))
        block("hp_heating_schedule", heat.get("currentBlockSetpoint"))
        setting = obj(heat.get("setting"))
        # OFF with an explicit null is a valid report. A missing key is incomplete.
        details.controller_temperature_inactive = (
            setting.get("power") == "OFF"
            and "temperature" in setting
            and setting["temperature"] is None
        )
        limits = obj(obj(heat.get("capabilities")).get("temperatureRangeInCelsius"))
        add("hp_controller_setting", number(obj(setting.get("temperature")).get("value")),
            power=code(setting.get("power")), minimum_temperature=number(limits.get("min")),
            maximum_temperature=number(limits.get("max")), temperature_step=number(limits.get("step")))
        mode = code(raw.get("spaceOperationMode"))
        add("hp_space_mode", SPACE_MODES.get(mode, "other" if mode else None), raw_mode=mode)
        feedback = code(heat.get("roomFeedbackMode"))
        guided = heat.get("roomGuidedModeActive")
        if feedback:
            add("hp_feedback", "AQUAREA Sync" if feedback == "AQUAREA_SYNC" else feedback,
                room_guided_mode_active=guided if isinstance(guided, bool) else None)
        flag(heat, "standbyActive", "hp_standby")
        overlay = obj(obj(heat.get("overlaySetpoint")).get("setpointValue"))
        flag(heat, "overlayActive", "hp_overlay",
             overlay_setpoint=number(overlay.get("value")) if overlay.get("valueType") == "TEMPERATURE_C" else None,
             manual_control_termination=termination(heat.get("manualControlTermination")))
        flag(heat, "loadShiftingActive", "hp_load_shift",
             load_shifting_termination=termination(heat.get("loadShiftingTermination")))
    return details


def parse_cop(raw):
    if raw.get("errors"):
        raise ValueError("COP query failed")
    node = raw
    for key in ("data", "home", "heatPump", "consumption", "cop"):
        if not isinstance(node, dict) or key not in node:
            raise ValueError("Missing COP response")
        node = node[key]
        if node is None:
            return {}
    if not isinstance(node, dict):
        raise ValueError("Unexpected COP response")
    return {key: number(node.get(field_name), 0, 50) for key, field_name in
            zip(COP_KEYS, ("heating", "domesticHotWater"))}


def fresh_details(c):
    data = c.data
    if (not data or data.rate_limited or not c.is_optional_polling_enabled("heat_pump_details")
            or data.heat_pump_serial != c._pump_serial or data.pump_details_at is None
            or time.monotonic() - data.pump_details_at > 2 * c._scan_interval * c.heat_pump_details_multiplier):
        return None
    return data.pump_details


def discover(coordinator, entry, add_entities, factory, binary):
    """Register each supported measurement once, including after live enablement."""
    added = set()

    def update():
        details = fresh_details(coordinator)
        if details is None:
            return
        serial = coordinator.data.heat_pump_serial
        keys = list(details.values)
        if details.efficiency is True:
            keys.extend(COP_KEYS)
        new = []
        for key in keys:
            if (key in BINARY) == binary and (serial, key) not in added:
                new.append(factory(coordinator, serial, key))
                added.add((serial, key))
        if new:
            add_entities(new)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))
