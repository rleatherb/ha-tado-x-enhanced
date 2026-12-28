"""DEV-007.3/4 simulated tests against actual coordinator, options and entity methods.

Run as a standalone script. No HA installation, network or credentials required.
"""
import ast
import asyncio
import importlib
import logging
import math
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from test_dev007a import ApiError, Clock, api_module, coordinator_module, make_home, poll, stub, ROOT

HomeAssistantError = type("HomeAssistantError", (Exception,), {})
import sys
sys.modules["homeassistant.exceptions"].HomeAssistantError = HomeAssistantError
registry = SimpleNamespace(entities={}, async_update_entity=Mock())
stub("homeassistant.helpers.entity_registry", async_get=lambda hass: registry,
     RegistryEntryDisabler=SimpleNamespace(INTEGRATION="integration"))
options = importlib.import_module("custom_components.tado_x.polling_options")
projection = importlib.import_module("custom_components.tado_x.api_projection")

METHODS = {"flow_temp": "get_flow_temperature_optimization",
           "hot_water": "get_domestic_hot_water_state"}
DETAILS = {"reason": "endpoint_unavailable", "http_status": 404}
ERROR404 = lambda: ApiError("do-not-log raw payload", status_code=404)


def endpoint(c, feature):
    return getattr(c.api, METHODS[feature])


def option_entry(c):
    hass = SimpleNamespace(config_entries=SimpleNamespace(
        async_update_entry=lambda entry, data: setattr(entry, "data", data)))
    entry = SimpleNamespace(entry_id=str(c.home_id),
                            data={"enable_hot_water": c.enable_hot_water,
                                  "enable_flow_temp": c.enable_flow_temp,
                                  "supplementary_poll_multiplier": c.supplementary_poll_multiplier})
    return hass, entry


def extract(file, original, methods, **namespace):
    tree = ast.parse((ROOT / "custom_components/tado_x" / file).read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == original)
    body = [n for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.name in methods]
    assert len(body) == len(methods), (original, methods)
    ns = dict(HomeAssistantError=HomeAssistantError, math=math, Any=object,
              _LOGGER=Mock(), _RELAY_DHW_KEYS={"boost_hot_water", "disable_hot_water", "resume_hot_water_schedule"},
              DHW_BOOST="BOOST", DHW_OFF="OFF", DHW_SCHEDULE="SCHEDULE",
              project_daily_api_usage=projection.project_daily_api_usage,
              _get_api_quota=lambda data: 20000)
    ns.update(namespace)
    class Base:
        available = True
    ns["Base"] = Base
    tree = ast.Module(body=[ast.ClassDef(name="Isolated", bases=[ast.Name(id="Base", ctx=ast.Load())],
                                        keywords=[], body=body, decorator_list=[])], type_ignores=[])
    exec(compile(ast.fix_missing_locations(tree), "<actual entity methods>", "exec"), ns)
    return ns["Isolated"]


Sensor = extract("sensor.py", "TadoXHomeSensor", {"available", "_theoretical_projection"})


def sensor(c, key):
    entity = Sensor()
    entity.coordinator = c
    entity.entity_description = SimpleNamespace(key=key)
    return entity


async def test_suspension():
    clock = Clock()
    with patch("time.monotonic", clock.monotonic), patch.object(coordinator_module, "date", clock):
        c, other = make_home(1), make_home(2)
        hass, entry = option_entry(c)
        await poll(other)
        for feature in METHODS:
            endpoint(c, feature).side_effect = ERROR404()
        with patch.object(coordinator_module._LOGGER, "warning") as warnings:
            await poll(c)
            assert c.health.state(30) == "degraded"
            assert len(c.health.optional_errors) == 2
            assert not c.health.suspended_optional_datasets
            assert c._capability_404_streak == {"hot_water": 1, "flow_temp": 1}
            original = sensor(c, "api_theoretical_daily_usage")._theoretical_projection()
            assert c.get_api_calls_per_update() == 10
            start = clock.time
            clock.time = start + 30
            await poll(c)
            assert c.health.suspended_optional_datasets == {"hot_water": DETAILS}
            assert c.health.state(30) == "degraded"
            assert c.health.optional_errors == {"flow_temp": "TadoXApiError"}
            assert endpoint(c, "flow_temp").await_count == 1
            p = sensor(c, "api_theoretical_daily_usage")._theoretical_projection()
            assert original.main - p.main == 2880
            assert original.supplementary == p.supplementary
            assert not sensor(c, "dhw_state").available
            assert sensor(c, "presence_state").available
            for step in (2, 3, 4):
                clock.time = start + step * 30
                await poll(c)
                assert endpoint(c, "hot_water").await_count == 2
                assert endpoint(c, "flow_temp").await_count == 1
            clock.time = start + 150
            await poll(c)
            assert c.health.suspended_optional_datasets == {key: DETAILS for key in METHODS}
            assert c.health.attributes(30)["suspended_optional_datasets"] == {key: DETAILS for key in METHODS}
            assert not c.health.optional_errors and not c.health.optional_error_details
            assert c.health.state(30) == "healthy_with_warnings"
            assert not c.data.has_flow_temp_control and c.data.dhw_state is None
            assert c.enable_flow_temp and c.enable_hot_water
            assert entry.data["enable_flow_temp"] and entry.data["enable_hot_water"]
            assert c.get_api_calls_per_update() == 8
            final = sensor(c, "api_theoretical_daily_usage")._theoretical_projection()
            assert original.total - final.total == 3456
            assert original.supplementary - final.supplementary == 576
            assert original.main - final.main == 2880
            await options.apply_polling_changes(hass, entry, c, {"supplementary_poll_multiplier": 1})
            c.invalidate_supplementary("flow_temp")
            await options.apply_polling_changes(hass, entry, c, {"enable_flow_temp": True})
            for i in range(6):
                clock.time += 30
                await poll(c)
            assert endpoint(c, "flow_temp").await_count == endpoint(c, "hot_water").await_count == 2
            logs = [call.args[0] % call.args[1:] for call in warnings.call_args_list]
            assert len([msg for msg in logs if "Polling for Flow Temperature suspended" in msg]) == 1
            assert len([msg for msg in logs if "Polling for Hot Water suspended" in msg]) == 1
            assert not any("raw payload" in msg for msg in logs)
        await poll(other)
        assert other.health.state(30) == "healthy" and not other.health.suspended_optional_datasets
        assert other.data.has_flow_temp_control and other.data.dhw_state == "OFF"
        assert c.api.get_rooms.await_count > 2 and c.data.rooms[1].heating_power == 10
        # Disabling clears suspension immediately; re-enable alone makes no calls.
        for feature in METHODS:
            before = endpoint(c, feature).await_count
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: False})
            assert feature not in c.health.suspended_optional_datasets
            assert not c.is_optional_polling_enabled(feature)
            await poll(c)
            assert endpoint(c, feature).await_count == before
            endpoint(c, feature).side_effect = None
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: True})
            assert c.is_optional_polling_enabled(feature)
            assert endpoint(c, feature).await_count == before
            await poll(c)
            assert endpoint(c, feature).await_count == before + 1
        assert c.data.has_flow_temp_control and c.data.dhw_state == "OFF"
        assert c.health.state(30) == "healthy"
        assert sensor(c, "dhw_state").available
        # Previously successful endpoints: never suspend, even after option reset.
        for feature in METHODS:
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: False})
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: True})
            endpoint(c, feature).side_effect = ERROR404()
        for _ in range(3):
            await poll(c)
        assert not c.health.suspended_optional_datasets and c.health.state(30) == "degraded"
        # Reload/new coordinator starts with fresh session evidence.
        restarted = make_home(c.home_id, 1)
        assert not restarted.health.suspended_optional_datasets and not restarted._capability_success
        await poll(restarted)
        assert restarted.health.state(30) == "healthy"


async def test_nonconsecutive_and_warm():
    clock = Clock()
    with patch("time.monotonic", clock.monotonic), patch.object(coordinator_module, "date", clock):
        for feature in METHODS:
            for intervening in (ApiError("forbidden", status_code=403),
                                ApiError("server", status_code=503),
                                ApiError("timeout", category="timeout"),
                                ApiError("network", category="network_error"),
                                ApiError("invalid", category="invalid_response", status_code=200),
                                ApiError("token", category="token_refresh_failed", status_code=404),
                                ValueError("bad data")):
                c = make_home(1, 1)
                endpoint(c, feature).side_effect = [ERROR404(), intervening, ERROR404(), ERROR404()]
                for i in range(3):
                    await poll(c)
                    assert feature not in c.health.suspended_optional_datasets
                await poll(c)
                assert c.health.suspended_optional_datasets[feature] == DETAILS
            for special in (api_module.TadoXRateLimitError("limit"), api_module.TadoXAuthError("auth"),
                            asyncio.CancelledError()):
                c = make_home(1, 1)
                endpoint(c, feature).side_effect = [ERROR404(), special, ERROR404(), ERROR404()]
                await poll(c)
                try:
                    await poll(c)
                except (asyncio.CancelledError, sys.modules["homeassistant.exceptions"].ConfigEntryAuthFailed):
                    pass
                assert feature not in c._capability_404_streak
                await poll(c)
                assert not c.health.suspended_optional_datasets
                await poll(c)
                assert c.health.suspended_optional_datasets[feature] == DETAILS
            c = make_home(1, 1)
            await poll(c)
            endpoint(c, feature).side_effect = ERROR404()
            for _ in range(3):
                await poll(c)
            assert c.health.state(30) == "degraded" and not c.health.suspended_optional_datasets
            assert c.data.has_flow_temp_control and c.data.dhw_state == "OFF"
            assert endpoint(c, feature).await_count == 4
        # Other optional features never use capability suspension.
        c = make_home(1, 1)
        await poll(c)
        assert c.data.mobile_devices == {} and c.health.state(30) == "healthy"
        c.api.get_mobile_devices.side_effect = ERROR404()
        c.api.get_weather.side_effect = ERROR404()
        for _ in range(4):
            await poll(c)
        assert not c.health.suspended_optional_datasets
        assert c.api.get_mobile_devices.await_count == c.api.get_weather.await_count == 5
        assert c.health.state(30) == "degraded"


async def test_obsolete_probe():
    for feature in METHODS:
        c = make_home(1, 1)
        hass, entry = option_entry(c)
        async def old_request():
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: False})
            await options.apply_polling_changes(hass, entry, c, {"enable_" + feature: True})
            raise ERROR404()
        endpoint(c, feature).side_effect = old_request
        await poll(c)
        assert feature not in c._capability_404_streak and feature not in c.health.optional_errors
        endpoint(c, feature).side_effect = ERROR404()
        await poll(c)
        assert feature not in c.health.suspended_optional_datasets
        await poll(c)
        assert c.health.suspended_optional_datasets[feature] == DETAILS

    # A later independent request during the same fetch changes both options:
    # both already-processed water snapshots must be discarded.
    c = make_home(1, 1)
    hass, entry = option_entry(c)
    async def during_holiday():
        await options.apply_polling_changes(hass, entry, c, {
            "enable_hot_water": False, "enable_flow_temp": False})
        await options.apply_polling_changes(hass, entry, c, {
            "enable_hot_water": True, "enable_flow_temp": True})
        return {"enabled": False}
    c.api.get_holiday_mode.side_effect = during_holiday
    await poll(c)
    assert c.data.dhw_state is None and not c.data.has_flow_temp_control
    c.api.get_holiday_mode.side_effect = None
    await poll(c)
    assert c.data.dhw_state == "OFF" and c.data.has_flow_temp_control


async def test_registry_preservation():
    c = make_home(1, 1)
    await poll(c)
    c.data.dhw_relay_actions_unverified = True
    hass, entry = option_entry(c)
    registry.entities = {
        "button.default_disabled": SimpleNamespace(platform="tado_x", domain="button",
            config_entry_id="1", unique_id="1_boost_hot_water", disabled_by="integration"),
        "select.explicit_user_disabled": SimpleNamespace(platform="tado_x", domain="select",
            config_entry_id="1", unique_id="1_dhw_mode", disabled_by="user"),
        "button.other_home": SimpleNamespace(platform="tado_x", domain="button",
            config_entry_id="2", unique_id="2_boost_hot_water", disabled_by="integration"),
        "button.previously_enabled": SimpleNamespace(platform="tado_x", domain="button",
            config_entry_id="1", unique_id="1_resume_hot_water_schedule", disabled_by=None),
    }
    registry.async_update_entity.reset_mock()
    try:
        # Unrelated change does not re-enable the OpenTherm default-disabled
        # relay, touch another home, or override a user's explicit disablement.
        await options.apply_polling_changes(hass, entry, c, {"enable_flow_temp": False})
        registry.async_update_entity.assert_not_called()
    finally:
        registry.entities = {}



async def test_entity_guards():
    # Actual method bodies with a stub HA base. Even stale cached data must not
    # permit writes when a feature is suspended.
    c = make_home(1, 1)
    await poll(c)
    c.data.dhw_setpoint = 50
    c.data.dhw_setpoint_min = 30
    c.data.dhw_setpoint_max = 65
    for feature in METHODS:
        c.health.suspended_optional_datasets[feature] = DETAILS.copy()
    names = ("boost_domestic_hot_water", "disable_domestic_hot_water", "resume_domestic_hot_water_schedule",
             "set_domestic_hot_water_temperature", "set_max_flow_temperature", "set_flow_temp_auto_adaptation")
    for name in names:
        setattr(c.api, name, AsyncMock())
    c.async_request_command_refresh = AsyncMock()
    button = extract("button.py", "TadoXButton", {"available", "async_press"})()
    button.coordinator = c
    button.entity_description = SimpleNamespace(key="boost_hot_water", press_fn=c.api.boost_domestic_hot_water)
    select = extract("select.py", "TadoXDhwModeSelect", {"available", "async_select_option"})()
    select.coordinator = c
    switch = extract("switch.py", "TadoXFlowTempAutoAdaptationSwitch", {"available", "_async_set_enabled", "async_turn_on", "async_turn_off"})()
    switch.coordinator = c
    number = extract("number.py", "TadoXMaxFlowTemperature", {"available", "async_set_native_value"})()
    number.coordinator = c
    dhw = extract("number.py", "TadoXDhwSetpoint", {"available", "async_set_native_value"})()
    dhw.coordinator = c
    for entity, method, args in ((button, "async_press", ()), (select, "async_select_option", ("BOOST",)),
                                 (switch, "async_turn_on", ()), (switch, "async_turn_off", ()),
                                 (number, "async_set_native_value", (40,)), (dhw, "async_set_native_value", (50,))):
        assert not entity.available
        try:
            await getattr(entity, method)(*args)
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("suspended command not blocked")
    assert not any(getattr(c.api, name).await_count for name in names)
    assert not c.async_request_command_refresh.await_count
    assert not sensor(c, "dhw_state").available
    assert sensor(c, "presence_state").available
    c.health.suspended_optional_datasets.clear()
    for entity in (button, select, switch, number, dhw):
        assert entity.available


async def main():
    await test_suspension()
    await test_nonconsecutive_and_warm()
    await test_obsolete_probe()
    await test_entity_guards()
    await test_registry_preservation()
    print("PASS: DEV-007B capability suspension, exact cadence and reset, consecutive cold-404 evidence, non-404/auth/rate/cancel handling, independent homes, API estimates, configuration and guarded entities")


if __name__ == "__main__":
    logging.basicConfig(level=logging.CRITICAL)
    asyncio.run(main())
