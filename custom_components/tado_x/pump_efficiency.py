"""Entry-scoped six-hour COP timer, independent of the main refresh."""
import asyncio
import time

from .heat_pump import COP_INTERVAL, fresh_details, parse_cop


class Efficiency:
    def __init__(self, hass, entry, coordinator, cache):
        self.hass = hass
        self.entry = entry
        self.c = coordinator
        self.cache = cache
        self.identity = None
        self.task = self.timer = None
        self.closed = False

    def eligible(self):
        c = self.c
        details = fresh_details(c)
        return bool(not self.closed and details and details.efficiency is True
                    and c.last_update_success and c.api.home_id == c.home_id
                    and c.data.home_id == c.home_id)

    def update(self):
        c = self.c
        identity = (self.entry.entry_id, c.home_id, c._pump_serial) if self.eligible() else None
        if identity != self.identity:
            self.stop_pending()
            self.identity = identity
            c.pump_cop = {}
            c.pump_cop_at = None
            c.health.optional_errors.pop("heat_pump_cop", None)
            c.health.optional_error_details.pop("heat_pump_cop", None)
        if not identity or self.task or self.timer:
            return
        now = time.monotonic()
        saved = self.cache.get(identity)
        if saved and now - saved[0] < COP_INTERVAL:
            c.pump_cop_at, c.pump_cop = saved
            self.schedule(COP_INTERVAL - (now - saved[0]))
            return
        if c.api.api_quota_remaining is not None and c.api.api_quota_remaining <= 20:
            return
        self.task = self.entry.async_create_background_task(
            self.hass, self.read(identity), "Tado X heat pump efficiency")

    def schedule(self, delay):
        self.timer = asyncio.get_running_loop().call_later(delay, self.due)

    def due(self):
        self.timer = None
        self.update()

    async def read(self, identity):
        # Yield before making a request, even with eager task creation.
        await asyncio.sleep(0)
        c = self.c
        try:
            async with asyncio.timeout(15):
                values = parse_cop(await c.api.get_heat_pump_cop())
        except Exception as err:
            if identity == self.identity and self.eligible():
                c.record_optional_failure("heat_pump_cop", err)
        else:
            if identity == self.identity and self.eligible():
                c.pump_cop_at = time.monotonic()
                c.pump_cop = values
                self.cache[identity] = (c.pump_cop_at, values)
                c.health.optional_errors.pop("heat_pump_cop", None)
                c.health.optional_error_details.pop("heat_pump_cop", None)
        finally:
            if self.task is asyncio.current_task():
                self.task = None
                if not self.closed and identity == self.identity:
                    self.schedule(COP_INTERVAL)
                    if c.data:
                        c.data.api_calls_today = c.api.api_calls_today
                        c.data.api_quota_remaining = c.api.api_quota_remaining
                        if c._save_api_stats_callback:
                            c._save_api_stats_callback()
                    c.async_update_listeners()

    def stop_pending(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.task:
            self.task.cancel()
            self.task = None

    def stop(self):
        self.closed = True
        self.stop_pending()
