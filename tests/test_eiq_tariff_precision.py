"""Offline EIQ tariff conversion checks with a mocked request layer.

Run as a standalone script; no Home Assistant installation, network, or Tado
credentials are needed.
"""
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from test_dev007a import api_module

ROOT = Path(__file__).resolve().parents[1] / "custom_components/tado_x"

# (tariff in main currency unit, expected tariffInCents)
CASES = (
    (0.85, 85),
    (0.29, 29),      # 0.29 * 100 == 28.999999999999996; int() gave 28
    (0.57, 57),      # 0.57 * 100 == 56.99999999999999; int() gave 56
    (1.15, 115),     # 1.15 * 100 == 114.99999999999999; int() gave 114
    (0.245, 24.5),   # 24.5p/kWh; int() gave 24
    (0.0612, 6.12),
    (0, 0),
    (1, 100),
    (100, 10000),
)


async def sent_payload(tariff, **kwargs):
    api = api_module.TadoXApi(Mock())
    api._home_id = 1
    api._request = AsyncMock()
    await api.set_eiq_tariff(tariff, **kwargs)
    api._request.assert_awaited_once()
    args, call_kwargs = api._request.await_args
    assert args[0] == "POST" and args[1].endswith("/homes/1/tariffs")
    return call_kwargs["json_data"]


async def check():
    for tariff, expected in CASES:
        payload = await sent_payload(tariff, unit="kWh", start_date="2026-01-01")
        cents = payload["tariffInCents"]
        assert cents == expected, (tariff, cents, expected)
        # Whole values stay integers so existing requests are unchanged.
        assert type(cents) is type(expected), (tariff, type(cents))
        assert payload["unit"] == "kWh" and payload["startDate"] == "2026-01-01"
        assert "endDate" not in payload

    payload = await sent_payload(0.29, unit="m3", start_date="2026-01-01",
                                 end_date="2026-12-31")
    assert payload["tariffInCents"] == 29 and payload["endDate"] == "2026-12-31"

    # The action selector must not round input to 0.01 before it reaches the API.
    services = (ROOT / "services.yaml").read_text()
    tariff_field = services.split("set_eiq_tariff:")[1].split("    unit:")[0]
    assert "step: any" in tariff_field and "step: 0.01" not in tariff_field


if __name__ == "__main__":
    asyncio.run(check())
    print("PASS: EIQ tariff conversion keeps whole cents exact and preserves fractional cents")
