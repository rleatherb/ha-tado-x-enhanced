"""Shared physical device metadata for the Home Assistant registry."""
from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DEVICE_DEFAULT_NAMES, DEVICE_MODELS, DOMAIN

if TYPE_CHECKING:
    from .coordinator import TadoXDataUpdateCoordinator


def physical_device_info(coordinator: TadoXDataUpdateCoordinator, serial: str) -> DeviceInfo:
    """Keep the existing serial identity and default names independent of model labels."""
    identifiers = {(DOMAIN, serial)}
    device = coordinator.data.devices.get(serial)
    if device is None:
        return DeviceInfo(identifiers=identifiers)

    code = device.device_type
    base = DEVICE_DEFAULT_NAMES.get(code, code)
    parent = str(coordinator.home_id)
    if device.room_id:
        parent += f"_{device.room_id}"
    if device.room_id and device.room_name:
        peers = sorted(
            item.serial_number for item in coordinator.data.devices.values()
            if item.room_id == device.room_id and item.device_type == code
        )
        if len(peers) > 1:
            base += f" {peers.index(serial) + 1}"
        name = f"{base} - {device.room_name}"
    else:
        name = f"{base} ({serial[-4:]})"

    return DeviceInfo(
        identifiers=identifiers,
        name=name,
        manufacturer="Tado",
        model=DEVICE_MODELS[code].label if code in DEVICE_MODELS else code,
        model_id=code or None,
        serial_number=device.serial_number,
        sw_version=device.firmware_version,
        via_device_id=coordinator.parent_device_ids[(DOMAIN, parent)],
    )
