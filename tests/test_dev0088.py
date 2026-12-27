"""Read-only monitoring regression tests using simulated HA and Tado responses."""
import ast
import asyncio
import json
import sys
import time
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock

from test_dev007a import stub, poll, make_api, Response
from test_dev007b import sensor, options, option_entry, ERROR404, HomeAssistantError
from test_dev0083 import home, root
from custom_components.tado_x.heat_pump import (
    parse_details, parse_cop, discover, COP_KEYS, BINARY, DISABLED, COP_INTERVAL, number)
from custom_components.tado_x.pump_efficiency import Efficiency

sys.modules["homeassistant.core"].callback = lambda f:f
sys.modules["homeassistant.helpers.event"].async_track_time_interval = Mock()
stub("homeassistant.helpers.device_registry",DeviceInfo=dict)


class Entity:
    available = True
    def __init__(self, coordinator):
        self.coordinator = coordinator


sys.modules["homeassistant.helpers.update_coordinator"].CoordinatorEntity = Entity
from custom_components.tado_x.pump_entity import PumpEntity


def load(file, name):
    cls = next(n for n in ast.parse((root/file).read_text()).body if getattr(n,"name","")==name)
    ns = vars(sys.modules["custom_components.tado_x.heat_pump"]).copy()
    ns.update(PumpEntity=PumpEntity, SensorEntity=object, BinarySensorEntity=object,
              SensorDeviceClass=NS(TEMPERATURE="temperature",TIMESTAMP="timestamp",ENUM="enum"),
              SensorStateClass=NS(MEASUREMENT="measurement"), UnitOfTemperature=NS(CELSIUS="C"),
              PERCENTAGE="%", EntityCategory=NS(DIAGNOSTIC="diagnostic"))
    exec(compile(ast.Module(body=[cls],type_ignores=[]),file,"exec"),ns)
    return ns[name]


def block(val, kind):
    return {"setpointType":kind,"setpointValue":{"valueType":"TEMPERATURE_C","value":val}}


def fixture():
    return dict(type="HEAT_PUMP",connection={"state":"CONNECTED"},spaceOperationMode="HEATING",
        supportsCalculatingEnergyEfficiency=True,
        heating=dict(available=True,roomGuidedModeActive=True,roomFeedbackMode="AQUAREA_SYNC",
            heatingActivityInPercent=36.5,currentBlockSetpoint=block("20.0","CUSTOM"),
            setting={"power":"ON","temperature":{"value":15}},loadShiftingActive=False,
            standbyActive=False,overlayActive=False),
        domesticHotWater=dict(available=True,currentBlockSetpoint=block("40.0","FALLBACK"),
            nextBlockSetpoint=block("49.0","TARGET"),nextBlockStartTime="2026-12-24T13:00:00+01:00",
            currentTemperatureInCelsius=48,heatingActivityInPercent=0,boostActive=False,
            tankIsFullyLoaded=True,manualOffActive=False))


def graphql(a,b):
    return {"data":{"home":{"heatPump":{"consumption":{"cop":{"heating":a,"domesticHotWater":b}}}}}}


def check_standby(c, entities):
    """Replay both issue #20 operating conditions on the same registered entities."""
    controller = entities["hp_controller_setting"]
    standby = entities["hp_standby"]
    assert standby._attr_entity_registry_enabled_default
    saved = c.data.pump_details
    original_time = c.data.pump_details_at
    serial = c.data.heat_pump_serial
    raw = fixture()
    heat = raw["heating"]
    heat["heatingActivityInPercent"] = 100
    room = parse_details(raw)
    c.data.pump_details = room
    assert controller.available and controller.native_value == 15
    assert controller.extra_state_attributes["power"] == "ON"
    assert standby.is_on is False and entities["hp_loaded"].is_on is True
    assert entities["hp_heating_activity"].native_value == 100
    assert entities["hp_water_schedule"].extra_state_attributes["setpoint_type"] == "FALLBACK"

    heat.update(standbyActive=True, setting={"power": "OFF", "temperature": None},
                heatingActivityInPercent=0)
    raw["domesticHotWater"].update(
        currentBlockSetpoint=block("49.0", "TARGET"),
        nextBlockSetpoint=block("40.0", "FALLBACK"),
        nextBlockStartTime="2026-12-24T16:00:00Z", currentTemperatureInCelsius=40,
        heatingActivityInPercent=100, tankIsFullyLoaded=False)
    c.data.pump_details = parse_details(raw)
    assert controller.available and controller.native_value is None
    assert controller.extra_state_attributes["power"] == "OFF"
    assert standby.available and standby.is_on is True
    assert entities["hp_space_mode"].native_value == "heating"
    assert entities["hp_heating_schedule"].native_value == 20
    assert entities["hp_heating_activity"].native_value == 0
    assert entities["hp_water_activity"].native_value == 100
    assert entities["hp_water_temperature"].native_value == 40
    assert entities["hp_water_schedule"].native_value == 49
    assert entities["hp_water_schedule"].extra_state_attributes["setpoint_type"] == "TARGET"
    assert entities["hp_water_next_temperature"].native_value == 40
    assert entities["hp_water_next_change"].native_value.isoformat() == "2026-12-24T16:00:00+00:00"
    assert entities["hp_loaded"].available and entities["hp_loaded"].is_on is False
    assert parse_cop(graphql(5.59, 2.51)) == {"hp_heating_cop": 5.59, "hp_water_cop": 2.51}

    c.data.pump_details_at -= 601
    assert not controller.available and controller.extra_state_attributes is None
    c.data.pump_details_at = original_time
    c.data.heat_pump_serial = "replacement"
    assert not controller.available and controller.extra_state_attributes is None
    c.data.heat_pump_serial = serial
    c.data.pump_details = None
    assert not controller.available
    for invalid in ({}, {"power": "OFF"}, {"power": "ON", "temperature": None},
                    {"power": "OFF", "temperature": {}}, {"temperature": None}):
        heat["setting"] = invalid
        c.data.pump_details = parse_details(raw)
        assert not controller.available and controller.extra_state_attributes is None
    c.data.pump_details = room
    assert controller.available and controller.native_value == 15
    assert controller.extra_state_attributes["power"] == "ON" and standby.is_on is False
    c.data.pump_details = saved


class Reply(Response):
    async def json(self):
        return graphql(5.58,2.48)


async def run():
    transport,api=make_api([Reply(200)])
    api.home_id=21
    assert parse_cop(await api.get_heat_pump_cop())["hp_water_cop"]==2.48
    call=transport.request.call_args
    assert call.args==("POST","https://ext.api.tado.com/apps/graphql")
    assert call.kwargs["json"]["variables"]=={"homeId":21}
    assert "mutation" not in call.kwargs["json"]["query"] and api.api_calls_today==1
    assert parse_cop(graphql(None, "2.48"))==dict(hp_heating_cop=None,hp_water_cop=2.48)
    for bad in (True, float("inf"), float("nan"), "nan", {}, []):
        assert number(bad) is None
    c=home(21)
    c.api.home_id=21
    c.last_update_success=True
    c.update_scan_interval(60)
    raw=fixture()
    read=c.api.get_heat_pump_details
    read.return_value=raw
    cop=c.api.get_heat_pump_cop=AsyncMock(return_value=graphql(5.58,2.48))
    hass,entry=option_entry(c)
    await poll(c)
    read.assert_not_awaited()
    for bad in (0,3,True,1.0):
        try:
            options.validate_polling_changes({"heat_pump_details_multiplier":bad})
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("invalid multiplier")
    await options.apply_polling_changes(hass,entry,c,{"enable_heat_pump":True})
    await poll(c)
    await poll(c)
    assert read.await_count==1 and c.api.get_heat_pump_state.await_count==2
    listeners=[]
    c.async_add_listener=listeners.append
    entry.async_on_unload=Mock()
    entry.async_create_background_task=lambda h,work,name:asyncio.create_task(work)
    cache={}
    worker=Efficiency(hass,entry,c,cache)
    worker.update()
    await worker.task
    assert c.pump_cop_at and worker.timer and cop.await_count==1
    worker.stop()
    worker=Efficiency(hass,entry,c,cache)
    worker.update()
    assert worker.timer and not worker.task and cop.await_count==1
    entities=[]
    for binary,cls in [(True,load("binary_sensor.py","PumpBinarySensor")),(False,load("sensor.py","PumpSensor"))]:
        discover(c,entry,entities.extend,cls,binary)
    for fn in listeners:
        fn()
    e={v.key:v for v in entities}
    assert len(entities)==len(e)==18 and len(BINARY)==6
    assert all(v.available for v in entities)
    assert DISABLED == {"hp_manual_off", "hp_feedback", "hp_overlay"}
    assert sum(v._attr_entity_registry_enabled_default for v in entities) == 15
    check_standby(c, e)
    assert e["hp_loaded"].is_on and e["hp_manual_off"].is_on is False
    assert e["hp_water_schedule"].native_value==40 and e["hp_water_next_temperature"].native_value==49
    assert e["hp_water_next_change"].native_value.hour==12
    assert e["hp_heating_activity"].native_value==36.5 and e["hp_water_activity"].native_value==0
    assert e["hp_heating_schedule"].native_value==20 and e["hp_controller_setting"].native_value==15
    assert e["hp_feedback"].extra_state_attributes["room_guided_mode_active"]
    assert e["hp_heating_cop"].native_value==5.58
    assert e["hp_space_mode"].native_value=="heating"
    for p in [root/"strings.json",*root.glob("translations/*.json")]:
        tr=json.loads(p.read_text())["entity"]
        for key in e:
            assert tr["binary_sensor" if key in BINARY else "sensor"][key]["name"]
        assert set(e["hp_space_mode"]._attr_options)==set(tr["sensor"]["hp_space_mode"]["state"])
    def projection():
        return sensor(c,"api_theoretical_daily_usage")._theoretical_projection()
    assert (projection().heat_pump,projection().details,projection().cop)==(1440,288,4)
    worker.timer.cancel()
    cache.clear()
    c.api.api_quota_remaining=20
    worker.due()
    assert not worker.task
    c.api.api_quota_remaining=15000
    cop.return_value={"errors":[{"message":"sensitive"}]}
    worker.update()
    await worker.task
    assert "heat_pump_cop" in c.health.optional_errors and e["hp_water_temperature"].available
    worker.timer.cancel()
    cop.return_value=graphql(5.59,None)
    worker.due()
    await worker.task
    assert "heat_pump_cop" not in c.health.optional_errors
    assert not e["hp_water_cop"].available and e["hp_heating_cop"].native_value==5.59
    c.data.pump_details_at-=601
    assert not e["hp_water_temperature"].available
    raw["domesticHotWater"]["available"]=False
    raw["supportsCalculatingEnergyEfficiency"]=False
    await options.apply_polling_changes(hass,entry,c,{"heat_pump_details_multiplier":1})
    await poll(c)
    worker.update()
    assert not worker.timer and not e["hp_heating_cop"].available
    assert not e["hp_loaded"].available and e["hp_feedback"].available
    assert projection().details==1440 and projection().cop==0
    raw["supportsCalculatingEnergyEfficiency"]=True
    await poll(c)
    cache.clear()
    cop.side_effect=asyncio.Event().wait
    worker.update()
    pending=worker.task
    await asyncio.sleep(0)
    await poll(c)
    assert not pending.done()
    await options.apply_polling_changes(hass,entry,c,{"enable_heat_pump":False})
    worker.update()
    await asyncio.gather(pending,return_exceptions=True)
    assert pending.cancelled() and not worker.timer and not any(v.available for v in entities)
    assert projection().details==0
    worker.stop()
    other=home(22)
    other.enable_heat_pump=True
    other.heat_pump_details_multiplier=1
    other.api.get_heat_pump_details.side_effect=ERROR404()
    for _ in range(3):
        await poll(other)
    assert other.api.get_heat_pump_details.await_count==2 and other.data.heat_pump_power==787
    assert "heat_pump_details" in other.health.suspended_optional_datasets
    assert "heat_pump_details" not in c.health.suspended_optional_datasets
    print("CK04 details, discovery and efficiency checks passed")


if __name__=="__main__":
    asyncio.run(run())
