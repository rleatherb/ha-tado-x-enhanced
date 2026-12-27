"""Offline CK04 regression. Run directly, using DEV-007 HA and HTTP fixtures."""
import ast
import asyncio
import json
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch
from test_dev007a import make_home, poll, Clock, make_api, Response, ROOT
from test_dev007b import options, option_entry, projection, ERROR404, sensor, HomeAssistantError

root = ROOT / "custom_components/tado_x"
device = dict(type="CK04", serialNumber="unit", connection={"state": "CONNECTED"})


def state(power, mode):
    return {"connectionState":"CONNECTED", "operationState":mode,
            "currentElectricityConsumptionInWatts":power}


def home(n):
    c = make_home(n)
    c.api.get_rooms_and_devices.return_value["otherDevices"] = [device.copy()]
    c.api.get_heat_pump_state = AsyncMock(return_value=state(787,"HEATING"))
    c.api.get_heat_pump_details = AsyncMock(return_value={"type":"HEAT_PUMP","connection":{"state":"CONNECTED"}})
    return c


class Base:
    available = True

    def __init__(self, coordinator):
        self.coordinator = coordinator


def load_sensor(clock):
    tree = ast.parse((root/"sensor.py").read_text())
    cls = next(n for n in tree.body if getattr(n,"name",None)=="TadoXHeatPumpSensor")
    cls.bases = [ast.Name(id="Base",ctx=ast.Load())]
    ns = dict(Base=Base, SensorDeviceClass=NS(POWER="power",ENUM="enum"),
              SensorStateClass=NS(MEASUREMENT="measurement"), DOMAIN="tado_x",
              DeviceInfo=dict, callback=lambda f:f, monotonic=clock.monotonic)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),
                 "<CK04 sensor>", "exec"),ns)
    return ns[cls.name]


async def form_checks():
    """Exercise the options method with lightweight stand-ins for HA form markers."""
    import runpy
    ns=runpy.run_path(str(root/"const.py"))
    def key(k, *, default=None):
        return k
    ns.update(vol=NS(Schema=lambda x:x,Required=key,Optional=key,All=lambda *a:a,
                     Coerce=lambda t:t,Range=lambda **k:k),
              selector=NS(SelectSelector=lambda x:x,SelectSelectorConfig=dict,
                          SelectOptionDict=dict,SelectSelectorMode=NS(DROPDOWN="dropdown")),
              section=lambda obj,config:obj, ConfigFlowResult=dict, Any=object,
              POLLING_KEYS=options.POLLING_KEYS,apply_polling_changes=options.apply_polling_changes)
    method=next(n for n in ast.walk(ast.parse((root/"config_flow.py").read_text()))
                if getattr(n,"name",None)=="async_step_init")
    exec(compile(ast.Module(body=[method],type_ignores=[]),"<options>","exec"),ns)
    c=home(8)
    hass,entry=option_entry(c)
    hass.data={"tado_x":{entry.entry_id:c}}
    entry.data.update(scan_interval=2700,has_auto_assist=False)
    ui=NS(hass=hass,config_entry=entry,async_show_form=dict,async_create_entry=dict)
    show=ns["async_step_init"]
    assert "heat_pump" not in (await show(ui))["data_schema"]
    await poll(c)
    choices=(await show(ui))["data_schema"]["heat_pump"]["heat_pump_multiplier"]["options"]
    assert [x["value"] for x in choices]==["1","2","5","10"] and "+32/" in choices[0]["label"]
    await show(ui,{"main_polling":{"has_auto_assist":False,"scan_interval":2700},
                   "heat_pump":{"enable_heat_pump":True,"heat_pump_multiplier":"5"}})
    assert c.enable_heat_pump and entry.data["heat_pump_multiplier"]==5
    assert c.heat_pump_multiplier==5
    c.api.get_heat_pump_state.assert_not_awaited()
    await poll(c)
    assert c.api.get_heat_pump_state.await_count==1


async def run():
    await form_checks()
    session, api = make_api([Response(200)])
    api.home_id = 17
    await api.get_heat_pump_state()
    assert session.request.call_args.args == ("GET","https://hops.tado.com/homes/17/heatPump/state")
    assert api.api_calls_today == 1
    clock = clock_instance
    S = load_sensor(clock)
    c = home(1)
    read = c.api.get_heat_pump_state
    await poll(c)
    read.assert_not_awaited()
    hass,entry = option_entry(c)
    async def change(**kwargs):
        await options.apply_polling_changes(hass,entry,c,kwargs)
    await change(enable_heat_pump=True,heat_pump_multiplier=1)
    read.assert_not_awaited()
    power, mode = [S(c,"unit","heat_pump_"+k) for k in ("power","mode")]
    assert power._attr_native_unit_of_measurement=="W" and power._attr_state_class=="measurement"
    assert power.device_info["identifiers"]=={("tado_x","unit")}
    assert not power.available
    for watts,raw,label in [(787,"HEATING","heating"),(854,"HEATING","heating"),(82,"NONE","idle"),
                             (0,"NONE","idle"),(450,"COOLING","cooling"),
                             (502,"DOMESTIC_HOT_WATER","hot_water"),(340,"FUTURE",None)]:
        read.return_value=state(watts,raw)
        await poll(c)
        assert power.available and power.native_value == watts
        assert mode.available and mode.native_value == label
    for invalid in [None, -1, True, float("nan"),"0"]:
        read.return_value=state(invalid,"HEATING")
        await poll(c)
        assert not power.available and mode.available
    read.return_value=state(12,"HEATING")
    await poll(c)
    clock.time+=61
    assert not power.available
    read.side_effect=ERROR404()
    await poll(c)
    await poll(c)
    assert not power.available and "heat_pump" in c.health.optional_errors
    assert c.is_optional_polling_enabled("heat_pump")
    read.side_effect=None
    read.return_value={"connectionState":"DISCONNECTED"}
    await poll(c)
    assert not power.available and not mode.available
    read.return_value=state(32,"NONE")
    await poll(c)
    await change(enable_heat_pump=False)
    assert not power.available and not mode.available
    other = home(2)
    other.enable_heat_pump=True
    other.api.get_heat_pump_state.side_effect=ERROR404()
    for _ in range(3):
        await poll(other)
    assert other.api.get_heat_pump_state.await_count==2
    assert "heat_pump" in other.health.suspended_optional_datasets
    assert "heat_pump" not in c.health.suspended_optional_datasets
    assert sensor(other,"api_theoretical_daily_usage")._theoretical_projection().heat_pump==0
    await change(enable_heat_pump=True)
    async def disable_during_read():
        await change(enable_heat_pump=False)
        return state(100,"HEATING")
    read.side_effect=disable_during_read
    await poll(c)
    assert not power.available and c.data.heat_pump_power is None
    read.side_effect=None
    await change(enable_heat_pump=True)
    read.reset_mock()
    for devices in ([],[device,dict(device,serialNumber="other")],
                    [dict(device,connection={"state":"DISCONNECTED"})],[]):
        c.api.get_rooms_and_devices.return_value["otherDevices"]=devices
        await poll(c)
        assert not power.available
    read.assert_not_awaited()
    try:
        await change(heat_pump_multiplier=2)
    except HomeAssistantError:
        pass
    else:
        raise AssertionError("configuration allowed without CK04")
    for multiplier in (1,2,5,10):
        h=home(3)
        h.enable_heat_pump=True
        h.heat_pump_multiplier=multiplier
        for n in range(11):
            if n==1:
                h.update_supplementary_settings(2)
            await poll(h)
            clock.time+=30
        assert h.api.get_heat_pump_state.await_count==1+10//multiplier
        for interval in [30,2700]:
            p=projection.project_daily_api_usage(quota=100,main_interval=interval,multiplier=5,
                weather=False,air_comfort=False,running_times=False,flow_temp=False,
                holiday_mode=False,mobile_devices=False,hot_water=False,schedule_enabled=False,
                schedule_interval=3600,room_count=5,heat_pump=True,heat_pump_multiplier=multiplier)
            assert p.total==86400/interval*(3+1/multiplier)
    for path in [root/"strings.json",*root.glob("translations/*.json")]:
        d=json.loads(path.read_text())
        fields={"enable_heat_pump","heat_pump_multiplier","heat_pump_details_multiplier"}
        section=d["options"]["step"]["init"]["sections"]["heat_pump"]
        assert fields==section["data"].keys()==section["data_description"].keys()
        assert fields<=d["services"]["set_polling_options"]["fields"].keys()
        assert set(S._modes.values())==d["entity"]["sensor"]["heat_pump_mode"]["state"].keys()
    print("CK04 offline checks passed")


if __name__=="__main__":
    clock_instance = Clock()
    with patch("time.monotonic", clock_instance.monotonic):
        asyncio.run(run())
