"""Offline device parsing, discovery and state checks with mocked HA."""
import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace as NS
from test_dev007a import make_home, poll

root = Path(__file__).resolve().parents[1] / "custom_components/tado_x"
tree = ast.parse((root / "sensor.py").read_text())


class Base:
    available = True

    def __init__(self, coordinator):
        self.coordinator = coordinator


def load_sensor():
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)
               and n.name in ("TadoXDeviceSensor", "TadoXControlMode")]
    classes[0].bases = [ast.Name(id="Base", ctx=ast.Load())]
    ns = dict(Base=Base, callback=lambda f: f, TadoXDeviceSensorEntityDescription=NS,
              EntityCategory=NS(DIAGNOSTIC="diagnostic"), SensorDeviceClass=NS(ENUM="enum"))
    code = ast.Module(body=classes, type_ignores=[])
    exec(compile("from __future__ import annotations\n" + ast.unparse(code),
                 "<device sensors>", "exec"), ns)
    return ns["TadoXControlMode"]


async def check():
    sensor = load_sensor()
    setup = next(n for n in tree.body if getattr(n, "name", "") == "async_setup_entry")
    discovery = next(n for n in setup.body if getattr(n, "name", "") == "add_control_modes")
    ids = set()
    for home in (1, 2):
        c = make_home(home)
        c.api.get_rooms.return_value = [{"id": 1, "name": "Office"}]
        receiver = dict(type="PR04", serialNumber="rx", thermInterfaceType="RELAY",
                        controlMode="GAS_BOILER")
        wired = dict(type="RU05", serialNumber="wall", batteryState="NORMAL")
        c.api.get_rooms_and_devices.return_value = {
            "rooms": [{"roomId": 1, "devices": [wired]}],
            "otherDevices": [receiver, dict(type="CK04", serialNumber="pump"),
                             dict(type="TR04", serialNumber="other", controlMode=False)]}
        await poll(c)
        entities = []
        ns = dict(coordinator=c, added_controls=set(), TadoXControlMode=sensor,
                  callback=lambda f: f, async_add_entities=entities.extend)
        exec(ast.unparse(discovery), ns)
        discover = ns["add_control_modes"]
        discover()
        discover()
        assert len(entities) == 1
        rx = entities[0]
        ids.add(rx._attr_unique_id)
        assert rx.native_value == "gas_boiler" and rx.available
        assert rx.extra_state_attributes == {"interface_type": "RELAY"}
        wired["controlMode"] = "UNDERFLOOR_HEATING"
        for code, expected in (("HEAT_PUMP","heat_pump"),
                               ("NO_TEMPERATURE_CONTROL","continuous_on_request"),
                               ("FUTURE","other"), (" ",None), (None,None),
                               ("GAS_BOILER","gas_boiler")):
            receiver["controlMode"] = code
            await poll(c)
            discover()
            assert len(entities) == 2
            assert entities[1].native_value == "underfloor_heating"
            assert not entities[1].extra_state_attributes
            assert rx.native_value == expected and rx.available == bool(expected)
            assert rx.extra_state_attributes.get("raw_control_mode") == (
                "FUTURE" if code == "FUTURE" else None)
        for path in [root/"strings.json", *(root/"translations").glob("*.json")]:
            translation = json.loads(path.read_text())["entity"]["sensor"]["control_mode"]
            assert set(translation["state"]) == set(rx.entity_description.options)
    assert len(ids) == 2


if __name__ == "__main__":
    asyncio.run(check())
