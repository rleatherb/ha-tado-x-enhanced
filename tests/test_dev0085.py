"""Standalone device catalogue checks using real coordinator processing and mock HA."""
import asyncio
from test_dev007a import make_home, poll, stub

stub("homeassistant.helpers.device_registry", DeviceInfo=dict)
from custom_components.tado_x.const import CHILD_LOCK_DEVICE_TYPES, DEVICE_MODELS, DOMAIN
from custom_components.tado_x.device_info import physical_device_info as info

MODELS = {
    "VA04": "Smart Radiator Thermostat X",
    "RU04": "Wired Smart Thermostat X (1st Gen)",
    "RU05": "Wired Smart Thermostat X (2nd Gen)",
    "SU04": "Wireless Temperature Sensor X (1st Gen)",
    "SU05": "Wireless Temperature Sensor X (2nd Gen)",
    "IB02": "Bridge X",
    "PR04": "Wireless Receiver X (UK)",
    "TR04": "Wireless Receiver X (EU)",
    "CK04": "Heat Pump Optimizer X",
}
BASES = {"VA04": "Radiator Valve X", "SU04": "Temperature Sensor X",
         "RU04": "Wired Smart Thermostat X", "TR04": "Wireless Receiver X", "IB02": "Bridge X"}


async def check():
    assert {k: v.label for k, v in DEVICE_MODELS.items()} == MODELS
    assert {k for k,v in DEVICE_MODELS.items() if v.family == "receiver"} == {"PR04", "TR04"}
    assert CHILD_LOCK_DEVICE_TYPES == {"VA04"}
    first, second = make_home(1), make_home(2)
    for c in (first, second):
        prefix = str(c.home_id)
        room = "Study " + prefix
        c.api.get_rooms.return_value = [{"id": 1, "name": room}, {"id": 2, "name": "Hall"}]
        c.parent_device_ids = {(DOMAIN, prefix): "home" + prefix,
                               (DOMAIN, prefix + "_1"): "room" + prefix,
                               (DOMAIN, prefix + "_2"): "hall" + prefix}
        def raw(code):
            return dict(type=code, serialNumber=prefix+code, firmwareVersion="1.2",
                        connection={"state": "CONNECTED"}, supportsIdentify=code=="ZZ99")
        room_devices = [raw(code) for code in ("VA04","RU04","RU05","SU04","SU05")]
        others = [raw(code) for code in ("IB02","TR04","PR04","CK04","ZZ99")]
        c.api.get_rooms_and_devices.return_value = {
            "rooms": [{"roomId": 1, "devices": room_devices}], "otherDevices": others}
        await poll(c)
        for code in (*MODELS, "ZZ99"):
            serial = prefix + code
            result = info(c, serial)
            assert result["model"] == MODELS.get(code, code)
            assert result["model_id"] == code and result["sw_version"] == "1.2"
            assert result["identifiers"] == {(DOMAIN, serial)}
            assert result["serial_number"] == serial and "name_by_user" not in result
            assert c.data.devices[serial].supports_identify == (code == "ZZ99")
            assigned = code in ("VA04","RU04","RU05","SU04","SU05")
            assert result["via_device_id"] == ("room" if assigned else "home") + prefix
            suffix = " - " + room if assigned else " (" + code + ")"
            assert result["name"] == BASES.get(code, code) + suffix
        assert info(c, "gone") == {"identifiers": {(DOMAIN, "gone")}}
        others[1]["roomId"] = 2
        room_devices.insert(0, dict(raw("VA04"), serialNumber=prefix+"VA04B"))
        await poll(c)
        assert info(c,prefix+"TR04")["via_device_id"] == "hall"+prefix
        assert info(c,prefix+"VA04")["name"] == "Radiator Valve X 1 - "+room
        assert info(c,prefix+"VA04B")["name"] == "Radiator Valve X 2 - "+room
        # A second EU receiver and a UK receiver must not follow the busiest room.
        extra = dict(raw("TR04"), serialNumber=prefix+"extra")
        others.append(extra)
        payload = c.api.get_rooms_and_devices.return_value
        hall = {"roomId": 2, "devices": []}
        payload["rooms"].append(hall)
        for count in (0, 8, 0):
            hall["devices"] = [dict(raw("VA04"), serialNumber=f"{prefix}valve{n}")
                               for n in range(count)]
            await poll(c)
            assert info(c, prefix+"TR04")["via_device_id"] == "hall"+prefix
            for suffix in ("extra", "PR04"):
                serial = prefix + suffix
                assert info(c, serial)["via_device_id"] == "home"+prefix
                assert all(c.data.devices[serial] not in r.devices for r in c.data.rooms.values())
        for ref in (1, None, 999, True, 1.0, [], {}, "unknown", 2):
            for item in others:
                item["roomId"] = ref
            await poll(c)
            valid = type(ref) is int and ref in (1, 2)
            for item in others:
                serial = item["serialNumber"]
                unit = c.data.devices[serial]
                assert unit.room_id == (ref if valid else None)
                assert unit.room_name == (c.data.rooms[ref].name if valid else None)
                assert sum(unit in r.devices for r in c.data.rooms.values()) == int(valid)
                parent = {1:"room", 2:"hall"}[ref] if valid else "home"
                assert info(c, serial)["via_device_id"] == parent+prefix
                assert info(c, serial)["identifiers"] == {(DOMAIN, serial)}
        await check_switches(c, prefix)
    assert first.data.devices.keys().isdisjoint(second.data.devices)


async def check_switches(c, prefix):
    """Exercise actual platform setup and command routing with stub HA classes."""
    import sys
    from types import SimpleNamespace as NS
    from unittest.mock import AsyncMock, Mock

    class Entity:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, coordinator):
            self.coordinator = coordinator

    stub("homeassistant.components")
    stub("homeassistant.components.switch", SwitchEntity=object, SwitchDeviceClass=NS(SWITCH="switch"))
    stub("homeassistant.config_entries", ConfigEntry=object)
    stub("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
    sys.modules["homeassistant.core"].callback = lambda fn: fn
    sys.modules["homeassistant.exceptions"].HomeAssistantError = Exception
    sys.modules["homeassistant.helpers.update_coordinator"].CoordinatorEntity = Entity
    from custom_components.tado_x import switch
    entities = []
    await switch.async_setup_entry(NS(data={DOMAIN: {prefix: c}}), NS(entry_id=prefix), entities.extend)
    locks = [e for e in entities if isinstance(e, switch.TadoXChildLockSwitch)]
    assert {e._attr_unique_id for e in locks} == {prefix+s+"_child_lock" for s in ("VA04", "VA04B")}
    c.api.set_child_lock = AsyncMock()
    c.api.set_open_window_detection = AsyncMock()
    c.api.set_flow_temp_auto_adaptation = AsyncMock()
    window = switch.TadoXOpenWindowSwitch(c, 1)
    flow = switch.TadoXFlowTempAutoAdaptationSwitch(c)
    for entity, write, args in [
        *((lock, c.api.set_child_lock, (lock._serial_number,)) for lock in locks),
        (window, c.api.set_open_window_detection, (1,)),
        (flow, c.api.set_flow_temp_auto_adaptation, ()),
    ]:
        events = []
        c.async_update_listeners.side_effect = lambda: events.append(("publish", entity.is_on))
        c.schedule_switch_refresh = Mock(
            side_effect=lambda: events.append(("schedule", entity.is_on)))
        assert entity.is_on is False
        write.side_effect = RuntimeError("simulated rejection")
        try:
            await entity.async_turn_on()
        except RuntimeError as error:
            assert str(error) == "simulated rejection"
        else:
            raise AssertionError("failed command was swallowed")
        assert not events and entity.is_on is False
        write.side_effect = lambda *a: events.append(("write", a[-1]))
        await entity.async_turn_on()
        write.assert_awaited_with(*args, True)
        if entity is window:
            assert window._room.open_window_ends_at is None
            window._room.open_window_ends_at = "2026-12-21T18:00:00Z"
        await entity.async_turn_off()
        write.assert_awaited_with(*args, False)
        assert events == [(event, value) for value in (True, False)
                          for event in ("write", "publish", "schedule")]
        assert c.schedule_switch_refresh.call_count == 2
        if entity is window:
            assert window._room.open_window_ends_at is None

    # Use the actual delayed helper with manually triggered timer callbacks.
    del c.schedule_switch_refresh
    timer = Mock(side_effect=lambda delay, callback: NS(
        delay=delay, fire=callback, cancel=Mock()))
    tasks = []
    c.hass = NS(loop=NS(call_later=timer), async_create_task=tasks.append)

    async def fire():
        handle = c._switch_timer
        assert handle.delay == 5 and not handle.cancel.called and not tasks
        handle.fire()
        assert c._switch_timer is None and len(tasks) == 1
        await tasks.pop()

    lock = locks[0]
    seen = []
    c.async_update_listeners.side_effect = lambda: seen.append(lock.is_on)

    async def immediate():
        await poll(c)
        seen.append(lock.is_on)

    c.async_request_refresh = AsyncMock(side_effect=immediate)
    await lock.async_turn_on()
    assert seen == [True] and not c.async_request_refresh.called
    await fire()
    assert seen == [True, False]  # acknowledged, then a successful stale read wins
    raw_valve = next(d for d in c.api.get_rooms_and_devices.return_value["rooms"][0]["devices"]
                     if d["serialNumber"] == lock._serial_number)
    raw_valve["childLockEnabled"] = True
    await poll(c)
    assert lock.is_on is True and locks[1].is_on is False
    assert c.async_request_refresh.await_count == 1

    # Failed supplementary read must not restore the pre-command cached flag.
    get_flow = c.api.get_flow_temperature_optimization
    fresh = c._supplementary_last_success["flow_temp"]
    get_flow.side_effect = RuntimeError("simulated optional failure")
    await flow.async_turn_on()
    pending = c._switch_timer
    await lock.async_turn_off()
    pending.cancel.assert_called_once()
    pending = c._switch_timer
    await lock.async_turn_on()
    pending.cancel.assert_called_once()
    assert lock.is_on and c.async_request_refresh.await_count == 1
    await fire()
    assert c.async_request_refresh.await_count == 2
    assert flow.is_on and c._supplementary_last_success["flow_temp"] == fresh
    assert "flow_temp" in c.health.optional_errors
    get_flow.side_effect = None
    get_flow.return_value = {"maxFlowTemperature": 45, "autoAdaptation": {"enabled": False}}
    c.invalidate_supplementary("flow_temp")
    await poll(c)
    assert flow.is_on is False and c.data.max_flow_temperature == 45
    other = make_home(998)
    other.hass = c.hass
    other.schedule_switch_refresh()
    independent = other._switch_timer
    await window.async_turn_on()
    pending = c._switch_timer
    c.stop_switch_refresh()
    pending.cancel.assert_called_once()
    c.schedule_switch_refresh()
    assert c._switch_timer is None and not tasks
    assert independent is other._switch_timer and not independent.cancel.called
    other.stop_switch_refresh()


if __name__ == "__main__":
    asyncio.run(check())
    print("DEV-008.5 catalogue, compatibility and two-home checks passed")
