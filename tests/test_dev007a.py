"""DEV-007.1/2 offline tests. Real integration modules, stub HA and fake API/clock.

Run as a standalone script; no Home Assistant installation, network, or Tado
credentials are needed.
"""
import asyncio
import importlib
import logging
import sys
import types
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import aiohttp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def stub(name, **attrs):
    module = types.ModuleType(name)
    module.__path__ = []
    module.__dict__.update(attrs)
    sys.modules[name] = module
    return module


stub("custom_components", __path__=[str(ROOT / "custom_components")])
stub("custom_components.tado_x", __path__=[str(ROOT / "custom_components/tado_x")])
stub("homeassistant")
stub("homeassistant.core", HomeAssistant=object)
stub("homeassistant.exceptions", ConfigEntryAuthFailed=type("ConfigEntryAuthFailed", (Exception,), {}))
stub("homeassistant.helpers")
stub("homeassistant.helpers.event", async_track_point_in_utc_time=Mock(return_value=lambda: None))
stub("homeassistant.util")
stub("homeassistant.util.ssl", get_default_context=lambda: None)
stub("homeassistant.util.dt", utcnow=lambda: datetime.now(timezone.utc))


class CoordinatorBase:
    def __class_getitem__(cls, _):
        return cls

    def __init__(self, *args, **kwargs):
        self.data = None
        self.update_interval = kwargs["update_interval"]
        self.async_update_listeners = Mock()


stub("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=CoordinatorBase,
     UpdateFailed=type("UpdateFailed", (Exception,), {}))
api_module = importlib.import_module("custom_components.tado_x.api")
coordinator_module = importlib.import_module("custom_components.tado_x.coordinator")
holiday_module = importlib.import_module("custom_components.tado_x.holiday_mode")
ApiError = api_module.TadoXApiError


class Clock:
    time = 1000.0
    day = date(2026, 12, 19)

    def monotonic(self):
        return self.time

    def today(self):
        return self.day


SUPPLEMENTARY = {
    "weather": ("get_weather", {"outsideTemperature": {"celsius": 12}}),
    "air_comfort": ("get_air_comfort", {"comfort": [{"roomId": 1}]}),
    "running_times": ("get_running_times", {"runningTimes": [{"zones": [{"id": 1, "runningTimeInSeconds": 42}]}]}),
    "flow_temp": ("get_flow_temperature_optimization", {"maxFlowTemperature": 40}),
    "holiday_mode": ("get_holiday_mode", {"enabled": False}),
}


def make_home(home_id, multiplier=5):
    api = types.SimpleNamespace(
        configure_quota_observation_interval=Mock(),
        get_rooms=AsyncMock(return_value=[{"id": 1, "heatingPower": {"percentage": 10}}]),
        get_rooms_and_devices=AsyncMock(return_value={"rooms": [], "otherDevices": []}),
        get_home_state=AsyncMock(return_value={"presence": "HOME"}),
        get_mobile_devices=AsyncMock(return_value=[]),
        get_domestic_hot_water_state=AsyncMock(return_value={"state": "OFF"}),
        **{name: AsyncMock(return_value=value) for name, value in SUPPLEMENTARY.values()},
        **{key: None for key in ("api_calls_today", "api_reset_time", "api_last_reset",
                                "api_last_observed_at", "has_auto_assist", "api_quota_limit",
                                "api_quota_remaining", "api_rolling_daily_usage")},
    )
    c = coordinator_module.TadoXDataUpdateCoordinator(
        None, api, home_id, str(home_id), scan_interval=30,
        supplementary_poll_multiplier=multiplier,
    )
    c.holiday_mode_manager = holiday_module.HolidayModeManager(None, c)
    return c


async def poll(c):
    c.data = await c._async_update_data()
    return c.data


def counts(c):
    return {feature: getattr(c.api, method).await_count for feature, (method, _) in SUPPLEMENTARY.items()}


def fail(c, status=404):
    for method, _ in SUPPLEMENTARY.values():
        getattr(c.api, method).side_effect = ApiError("secret body", status_code=status)


def recover(c):
    for method, _ in SUPPLEMENTARY.values():
        getattr(c.api, method).side_effect = None


async def test_polling():
    clock = Clock()
    with patch("time.monotonic", clock.monotonic), patch.object(coordinator_module, "date", clock):
        for multiplier in (2, 5, 10):
            # First poll fails for each supplementary feature; no cache exists.
            c = make_home(1, multiplier)
            other = make_home(2, multiplier)
            fail(c)
            await poll(c)
            assert all(n == 1 for n in counts(c).values())
            assert not set(c._supplementary_last_success).intersection(SUPPLEMENTARY)
            assert c.health.state(30) == "degraded"
            assert c.data.running_times == {}
            assert c.health.attributes(30)["failed_optional_dataset_details"]["flow_temp"] == {
                "category": "not_found", "http_status": 404}
            await poll(other)
            assert other.health.state(30) == "healthy"
            initial = clock.time
            c.api.get_rooms.return_value = [{"id": 1, "heatingPower": {"percentage": 85}}]
            for index in range(1, multiplier):
                clock.time = initial + 30 * index
                await poll(c)
                assert all(n == 1 for n in counts(c).values())
                assert c.data.rooms[1].heating_power == 85
                assert c.data.running_times == {}
                assert c.health.state(30) == "degraded"
            assert c.api.get_mobile_devices.await_count == multiplier
            assert c.api.get_domestic_hot_water_state.await_count == multiplier
            # Next configured attempt succeeds. Normal core and other home unaffected.
            clock.time = initial + 30 * multiplier
            recover(c)
            await poll(c)
            assert all(n == 2 for n in counts(c).values())
            assert c.health.state(30) == "healthy"
            assert not c.health.attributes(30)["failed_optional_dataset_details"]
            assert c.data.rooms[1].running_time_today_seconds == 42
            assert c.data.weather.outdoor_temperature == 12
            assert all(n == 1 for n in counts(other).values())
            success_time = {key: c._supplementary_last_success[key] for key in SUPPLEMENTARY}
            clock.time += 30 * multiplier
            fail(c, 503)
            await poll(c)
            assert all(c._supplementary_last_success[key] == value for key, value in success_time.items())
            assert c.data.rooms[1].running_time_today_seconds == 42
            assert c.data.weather.outdoor_temperature == 12
            assert c.data.max_flow_temperature == 40
            assert c.holiday_mode_manager.data == {"enabled": False}
            clock.time += 30
            await poll(c)
            assert all(n == 3 for n in counts(c).values())
            # Date rollover triggers one early read; old-day data never reused.
            clock.day += timedelta(days=1)
            await poll(c)
            assert counts(c)["running_times"] == 4
            assert c.data.running_times == {}
            assert c.data.rooms[1].running_time_today_seconds == 0
            await poll(c)
            assert counts(c)["running_times"] == 4
            # A flow write invalidates just its own cadence.
            recover(c)
            before = counts(c)
            c.invalidate_supplementary("flow_temp")
            await poll(c)
            assert counts(c)["flow_temp"] == before["flow_temp"] + 1
            assert counts(c)["weather"] == before["weather"]
            # Live multiplier change keeps cache but permits a fresh read.
            c.update_supplementary_settings(1)
            before = counts(c)
            await poll(c)
            assert all(counts(c)[k] == n + 1 for k, n in before.items())
            before = counts(c)
            await poll(c)
            assert all(counts(c)[k] == n + 1 for k, n in before.items())
            clock.time += 500
        # An explicit Holiday read still bypasses the limit; its failure defers routine polling.
        c = make_home(3)
        await poll(c)
        clock.time += 140
        c.api.get_holiday_mode.side_effect = ApiError("failed", status_code=503)
        try:
            await c.holiday_mode_manager.refresh(source="button")
        except ApiError:
            pass
        else:
            raise AssertionError("direct failure was swallowed")
        clock.time += 10
        await poll(c)
        assert counts(c)["holiday_mode"] == 2
        assert counts(c)["weather"] == 2
        c.api.get_holiday_mode.side_effect = None
        await c.holiday_mode_manager.refresh(source="button")
        assert counts(c)["holiday_mode"] == 3
        c.holiday_mode_manager.configure_polling(False)
        await c.holiday_mode_manager.refresh(source="button")
        assert counts(c)["holiday_mode"] == 4
        await poll(c)
        assert counts(c)["holiday_mode"] == 4
        # Diagnostics react to changes of status (not just exception class).
        c.record_optional_failure("weather", ApiError("sensitive-raw-payload", status_code=403))
        with patch.object(coordinator_module._LOGGER, "warning") as warning:
            c.record_optional_failure("weather", ApiError("different-secret", status_code=403))
            warning.assert_not_called()
            c.record_optional_failure("weather", ApiError("different-secret", status_code=404))
            warning.assert_called_once()
            assert "secret" not in str(warning.call_args)
        c.enable_weather = False
        await poll(c)
        assert "weather" not in c.health.optional_errors
        assert "weather" not in c.health.optional_error_details


class Response:
    def __init__(self, status, malformed=False):
        self.status = status
        self.headers = {}
        self.content_length = 0 if status == 204 else 1
        self.malformed = malformed

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def text(self):
        raise AssertionError("HTTP error body should not be read")

    async def json(self):
        if self.malformed:
            raise ValueError("secret-payload")
        return {"ok": True}


def make_api(responses):
    sess = types.SimpleNamespace(request=Mock(side_effect=responses))
    api = api_module.TadoXApi(sess, access_token="fake-token", refresh_token="fake-refresh",
                              token_expiry=datetime.now() + timedelta(minutes=5))
    return sess, api


async def test_api():
    for status, category in [(400, "bad_request"), (403, "forbidden"), (404, "not_found"),
                             (405, "method_not_allowed"), (408, "timeout"),
                             (503, "server_error"), (418, "http_error")]:
        sess, api = make_api([Response(status)])
        try:
            await api._request("GET", "https://example.invalid")
        except ApiError as error:
            assert error.status_code == status and error.category == category
            assert str(error) == f"API error: HTTP {status}"
        else:
            raise AssertionError("HTTP failure not raised")
        assert sess.request.call_count == 1
    for status in (403, 404, 503):
        # Retry after 401 retains the final HTTP status.
        sess, api = make_api([Response(401), Response(status)])
        api._refresh_after_401 = AsyncMock()
        try:
            await api._request("GET", "https://example.invalid")
        except ApiError as error:
            assert error.status_code == status
        else:
            raise AssertionError("retry failure not raised")
        assert sess.request.call_count == 2 and api._refresh_after_401.await_count == 1
    for responses, exception in [([Response(429)], api_module.TadoXRateLimitError),
                                  ([Response(401), Response(429)], api_module.TadoXRateLimitError),
                                  ([Response(401), Response(401)], api_module.TadoXAuthError)]:
        _, api = make_api(responses)
        api._refresh_after_401 = AsyncMock()
        try:
            await api._request("GET", "https://example.invalid")
        except exception:
            pass
        else:
            raise AssertionError("special handling lost")
    for error, category, status in [(asyncio.TimeoutError(), "timeout", None),
                                     (aiohttp.ClientError("secret-url"), "network_error", None),
                                     (Response(200, malformed=True), "invalid_response", 200)]:
        _, api = make_api([error])
        try:
            await api._request("GET", "https://example.invalid")
        except ApiError as exc:
            assert exc.category == category and exc.status_code == status
            assert "secret" not in str(exc)
        else:
            raise AssertionError("non-HTTP failure not classified")
    _, api = make_api([Response(200), Response(204)])
    assert await api._request("GET", "https://example.invalid") == {"ok": True}
    assert await api._request("GET", "https://example.invalid") is None


async def main():
    await test_polling()
    await test_api()
    print("PASS: DEV-007A polling cadence, retry/no-cache/midnight, cache preservation, two homes, direct reads, option changes, health transitions and safe HTTP/error classification")


if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(main())
