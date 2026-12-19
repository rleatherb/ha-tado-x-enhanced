"""Standalone Coordinator Health warning-state and precedence tests."""
import ast
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

root = Path(__file__).resolve().parents[1] / "custom_components" / "tado_x"
spec = importlib.util.spec_from_file_location("health", root / "coordinator_health.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with patch.object(module, "monotonic", return_value=100) as clock:
    h, other = module.CoordinatorHealth(), module.CoordinatorHealth()
    assert h.state(30) == "initialising"
    h.suspended_optional_datasets["flow_temp"] = {"reason": "endpoint_unavailable", "http_status": 404}
    assert h.state(30) == "initialising"
    h.begin()
    clock.return_value = 101
    h.finish("success")
    assert h.state(30) == "healthy_with_warnings"
    assert h.outcome == "success"
    assert h.attributes(30)["suspended_optional_datasets"]["flow_temp"]["http_status"] == 404
    assert h.successes == 1 and h.failures == 0
    other.begin()
    other.finish("success")
    assert other.state(30) == "healthy"
    h.request_command_refresh()
    h.begin()
    h.finish("success")
    assert h.command_outcome == "success"
    h.optional_errors["weather"] = "TadoXApiError"
    assert h.state(30) == "degraded"
    h.request_command_refresh()
    h.begin()
    h.finish("success")
    assert h.command_outcome == "degraded"
    h.optional_errors.clear()
    assert h.state(30) == "healthy_with_warnings"
    for outcome in ("rate_limited", "authentication_required", "error"):
        h.begin()
        h.finish(outcome)
        assert h.state(30) == outcome
    clock.return_value = 192
    assert h.state(30) == "stale"
    h.outcome = "rate_limited"
    assert h.state(30) == "rate_limited"
    h.outcome = "authentication_required"
    assert h.state(30) == "authentication_required"
    h.begin()
    h.finish("success")
    assert h.state(30) == "healthy_with_warnings"
    h.suspended_optional_datasets["hot_water"] = {"reason": "endpoint_unavailable", "http_status": 404}
    h.suspended_optional_datasets.pop("flow_temp")
    assert h.state(30) == "healthy_with_warnings"
    h.suspended_optional_datasets.clear()
    assert h.state(30) == "healthy"
    assert module.CoordinatorHealth().state(30) == "initialising"

# Parse actual sensor state choices and translation sets. All languages must
# advertise the exact same machine-state values, and the display label in English.
tree = ast.parse((root / "sensor.py").read_text())
sensor = next(node for node in tree.body if isinstance(node, ast.ClassDef)
              and node.name == "TadoXCoordinatorHealthSensor")
options = next(ast.literal_eval(node.value) for node in sensor.body
               if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_attr_options" for t in node.targets))
assert len(options) == len(set(options)) == 8
for path in [root / "strings.json", *sorted((root / "translations").glob("*.json"))]:
    states = json.loads(path.read_text())["entity"]["sensor"]["coordinator_health"]["state"]
    assert set(states) == set(options), path
    if path.name in ("strings.json", "en.json"):
        assert states["healthy_with_warnings"] == "Healthy with warnings"
    assert all(states.values()), path

# Health sensor transition logging should not repeat the feature's own warning.
method = next(n for n in sensor.body if isinstance(n, ast.FunctionDef) and n.name == "_check_health")
logger = Mock()
ns = {"callback": lambda fn: fn, "_LOGGER": logger}
exec(compile(ast.Module(body=[method], type_ignores=[]), "<sensor health check>", "exec"), ns)
entity = SimpleNamespace(native_value="healthy", _previous_health=None,
                         coordinator=SimpleNamespace(home_id=1), async_write_ha_state=Mock())
check = ns["_check_health"]
check(entity)
entity.native_value = "degraded"
check(entity)
assert logger.warning.call_count == 1
entity.native_value = "healthy_with_warnings"
check(entity)
check(entity)
assert logger.warning.call_count == 1 and logger.info.call_count == 1
entity.native_value = "healthy"
check(entity)
assert logger.info.call_count == 2
assert entity.async_write_ha_state.call_count == 5
print("PASS: DEV-007C eight health states, precedence, command outcomes, translations and transition logging")
