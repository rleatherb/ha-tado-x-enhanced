# Devices, Entities and Attributes

### Supported Devices

The integration recognises these physical models. Home Assistant receives the descriptive model and the code as separate registry fields. The device name may still contain the original short name or model code. This preserves established naming and room numbering. Unknown codes remain visible under their original type.

| Model code | Model description |
| :--- | :--- |
| VA04 | Smart Radiator Thermostat X |
| RU04 | Wired Smart Thermostat X (1st Gen) |
| RU05 | Wired Smart Thermostat X (2nd Gen) |
| SU04 | Wireless Temperature Sensor X (1st Gen) |
| SU05 | Wireless Temperature Sensor X (2nd Gen) |
| IB02 | Bridge X |
| TR04 | Wireless Receiver X (EU) |
| PR04 | Wireless Receiver X (UK) |
| CK04 | Heat Pump Optimizer X |

Available entities depend on hardware and API responses. Model recognition alone does not enable commands. Both receiver variants can expose home-level hot water controls when supported by the installation.

### Switch state after a command

Child Lock, Open Window and Flow Temperature Auto-Adaptation report the requested state when Tado accepts the command. The integration requests one coordinator refresh five seconds after the last of these commands is acknowledged in that home. Scheduled polling continues independently. This first change confirms API acceptance only. The next successful read can correct it, even if that read briefly returns the previous value. Automations watching state changes can observe both transitions. Dismissing Open Window immediately clears its expiry. A newly activated window receives its expiry from Tado.

## Tado X Home

| Controls | Type | Description | Version |
| :--- | :--- | :--- | :---: |
| Boost All | Button | Apply a heating boost to all rooms for 30 minutes |  |
| Boost Hot Water | Button | Apply a heating boost to the hot water for 1 hour | 1.0.0 |
| Hot Water Temperature | Number | Supported DHW setpoint and API constraints | 1.4.0 |
| Hot Water Mode | Selector | Off / Schedule / Boost | 1.0.0 |
| Presence Mode | Selector | Home / Away / Away (Geofencing) |  |
| Resume Hot Water Schedule | Button | Resume hot water schedule | 1.0.0 |
| Resume Schedules | Button | Resume heating schedules |  |
| Turn Off All | Button | Turn off heating to all rooms |  |
| Turn Off Hot Water | Button | Turn off hot water heating | 1.0.0 |


| Sensors | Description | Version |
| :--- | :--- | :---: |
| Heating Time Today | Whole-home Minder running time today in hours (two decimals), using the home summary, not the sum of overlapping room times; available when Running Times is enabled. | 1.4.0 |
| API calls today | The number of API calls made in the current 24-hour period. With an auto-assist subscription up to 20,000 calls can be made; without that only 100 calls are allowed. |  |
| API current usage | Shows the percentage of the current daily allowance that has been used. |  |
| API estimated daily usage | Estimates how the current usage rate will impact the daily allowance. Useful when configuring polling frequency and can exceed **100%**. It uses a rolling 60-minute window of server-reported quota observations (minimum 10 minutes before a provisional estimate is available). After restart, quota reset or quota-counter correction, it temporarily displays `Unknown` while collecting observations. | 1.0.0 |
| API theoretical daily usage | Immediate percentage projection of periodic API calls using the current main interval, supplementary and CK04 multipliers, supported COP polling, enabled features, independent schedule checking and room count. Attributes break down expected calls/day by category. Does not include unpredictable manual actions, retries or startup requests; not a guaranteed upper bound. | 1.2.0, updated in 1.5.0 |
| API quota limit | Depends on whether an auto-assist subscription is present. |  |
| API quota remaining | The number of API calls that remain within the daily allowance. |  |
| API reset time | The daily API allowance is reset each day. The time that this happens varies between different users. This sensor monitors the API calls remaining to determine when the reset time will be. Note that this sensor will read 'Unknown' for up to 24 hours after first being installed, while the integration is determining when the reset time is. | 1.0.0 |
| Hot water boost ends | If water heating is boosted, this sensor records when the boost period will end. It is Unknown if water heating is not boosted. | 1.0.0 |
| Hot water next schedule change | Records the time for the next scheduled water heating change. Available when Tado provides a next-change timestamp in `SCHEDULE_ON` or `SCHEDULE_OFF` state; otherwise Unknown (including Away modes, explicitly Off, or no forthcoming change) | 1.0.0 |
| Hot Water State | Records the status for hot water heating. This can be `OFF` / `AWAY_OFF` / `AWAY_ON` / `SCHEDULE_ON` / `SCHEDULE_OFF` / `BOOST`. Explicitly switching hot water off can produce `OFF` even while the home is Away; `AWAY_OFF` is a distinct API state. The Hot Water Mode selector maps `OFF` to Off and the Away schedule states to Schedule | 1.0.0 |
| Outdoor Temperature | The outdoor temperature as returned by Tado for your location |  |
| Solar Intensity | A percentage as returned by Tado for your location |  |
| Weather State | The weather description as returned by Tado for your location. Depends on weather being selected in the home configuration. |  |


#### API usage estimates

The 60-minute rolling estimate is based on observed consumption and can under- or overestimate when polling is infrequent; its freshness allowance follows the configured main polling interval. The theoretical estimate is immediate and based on periodic workload assumptions. Neither calculation requires additional API calls; neither is a guaranteed upper bound.

| Diagnostic | Description | Version |
| :--- | :--- | :---: |
| Coordinator Health | Refresh health and command outcome diagnostics, including Healthy with warnings and suspended optional datasets. | 1.4.0, updated in 1.4.1 and 1.5.0 |
| Tado Home ID | The internal Tado identifier for this home. | 1.0.0 |


## Tado X Room

| Controls | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| ROOMNAME | Climate | Climate device associated with the room. Allows temperature control, HVAC modes (Heat/Off/Auto), Pre-set modes (schedule/Home/Away/auto) |  |
| Open Window | Switch | On if an open window is detected (only available with an auto-assist subscription). Can be set to Off to cancel the open window state if required. |  |


| Sensors | Type | Description | Version |
| :--- | :--- | :--- | :---: |
| Comfort Level | Sensor (text) | As returned by Tado |  |
| Heating | Binary sensor | Normal or Hot (when calling for heat) |  |
| Heating Power | Sensor (percentage) | The level of heat required, from 0% to 100% |  |
| Heating Time Today | Sensor (hours) | Minder-reported running time today, to two decimal places; historical final totals may be higher. | 1.4.0 |
| Humidity | Sensor (percentage) | The humidity of the room |  |
| Humidity Level | Sensor (text) | As returned by Tado |  |
| Manual Control | Binary sensor | Off if the temperature is being set using the current schedule. On if the temperature is set to a custom value. |  |
| Next Schedule Change | Sensor (timestamp) | Date and time when the next schedule will start | 1.0.0 |
| Next Schedule Power | Sensor (text) | Scheduled `ON` or `OFF` state at the next change, when available | 1.0.0 |
| Next Schedule Temperature | Sensor (temperature) | Target temperature at the next scheduled change, when available | 1.0.0 |
| Temperature | Sensor | The current room temperature |  |
| Window Open | Binary sensor | On if an open window is detected (only available with an auto-assist subscription) |  |


| Diagnostic | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Tado Room ID | Diagnostic sensor | Internal room identifier, unique only within a home. | 1.4.0 |

| Configuration | Type | Description | Version |
| :--- | :--- | :--- | :---: |
| Refresh Schedule | Button | Click to refresh the heating schedule information. Schedules are refreshed periodically, but if the heating timing is altered from the Tado app, it is possible for the Home Assistant settings to be out of sync. Click this button to update the settings. | 1.0.0 |
| Restore schedule profile | Selector | Loads a saved heating schedule for the room. See Heating Schedules for a full description. | 1.0.0 |
| Save schedule profile | Selector | Saves the current room's heating schedule to one of the named locations. See Heating Schedules for a full description | 1.0.0 |
| Termination Type | Selector | For each room, the Tado app allows setting of how manual device control will alter the temperature. Allowed settings: `TIMER` - the new temperature lasts for Timer Duration; `MANUAL` - the new temperature is set indefinitely, until you resume schedule; `NEXT_TIME_BLOCK` - the new temperature is set until the next scheduled change | 1.0.0 |
| Timer Duration | Number | This sets the length of time associated with Termination Type of Timer. | 1.0.0 |

The Restore schedule profile selector also exposes match information as attributes:

| Restore schedule profile attributes | Values | Description | Version |
| :--- | :--- | :--- | :--- |
| `match_status` | Matched / Custom / Unknown | Whether the live Home/Away schedule matches a known profile, differs from all known profiles, or could not be determined | 1.0.0 |
| `matching_profiles` | List of names | All effective profiles matching the most recently read live Home/Away schedule | 1.0.0 |
| `last_applied_profile` | Name or null | Profile most recently applied through the integration | 1.0.0 |
| `saved_profiles` | List of names | Profiles saved specifically for this room (not all home defaults) | 1.0.0 |


### Room schedule profiles

The four named profiles are **Normal**, **Alternative**, **Eco** and **Not in use**. Each profile can store the room's full Home weekly schedule **and** Away configuration (including Away temperature and preheating where supported).

A room-specific profile takes precedence over its matching home-wide default on ordinary restore. To restore the home-wide template explicitly, use `tado_x.restore_schedule_profile_default` in **Developer Tools → Actions**. The default-profile selectors are not on the room device page. If no custom home default is saved, the integration has a predefined factory fallback. Custom home-wide profile classes can be created with `tado_x.create_schedule_profile`. Saving or resetting a default does **not** immediately alter active room schedules.

The integration initially captures the current room schedule as **Normal** if that room profile is missing. The **Custom** indication is based on the most recent comparison; when automatic checks are off, use **Refresh Schedule** to detect changes made outside Home Assistant.

### Home-device schedule controls

The Tado X Home device also offers **Refresh all room schedules** (button), **Restore all room schedules** (selector), and **Save all room schedules as** (selector). These operate on all eligible rooms in that home, not on individual room devices. Save reads each room's current Home schedule and Away settings directly from the Tado API before storing them; no prior manual refresh is needed. Restore applies both. See [Heating Schedules](SCHEDULES.md) for the profile selection, `Custom` no-op and partial-failure behaviour.

## Tado X Devices

These fields apply to physical devices when supplied by Tado.

For both receiver variants and other devices listed separately from rooms, the integration uses a room only when Tado supplies a valid reference to that room in the same home. Otherwise the home is the parent. This affects the Home Assistant device hierarchy and leaves Tado configuration unchanged. Only Smart Radiator Thermostat X (VA04) devices receive a Child Lock switch.

| Device info | Description | Version |
| :--- | :--- | :---: |
| Firmware | Shows the firmware version associated with the device |  |
| Serial number | Gives the serial number of the Tado X device | 1.0.0 |



| Configuration | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Blink Display | Button | Identify the physical device by flashing its display/indicator, when `supportsIdentify` is true. | 1.4.0 |

This configuration control applies to every physical device model below, but only if the API advertises identification support.

## Tado Radiator Valve X

Blink Display: available under Configuration when the device advertises identification support.

| Controls | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Child lock | Switch | Allows the child lock state to be read or set |  |


| Sensors | Description | Version |
| :--- | :--- | :--- |
| Battery | Normal, Low or Depleted where reported |  |
| Battery Low | On for low or depleted battery |  |
| Connectivity | Connected if device is connected |  |
| Device Temperature | Temperature as recorded by the device |  |
| Temperature Offset | Temperature offset as applied by the device |  |


## Tado Wireless Temperature Sensor X (SU04 and SU05)

Blink Display: available under Configuration when the device advertises identification support.

| Sensors | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Battery | Sensor | Normal, Low or Depleted where reported |  |
| Battery Low | Binary sensor (battery) | On for low or depleted battery |  |
| Connectivity | Binary sensor (connectivity) | Connected if device is connected |  |
| Device Temperature | Sensor (temperature) | Temperature as recorded by the device |  |
| Temperature Offset | Sensor (temperature) | Temperature offset as applied by the device |  |


## Tado Bridge X

Blink Display: available under Configuration when the device advertises identification support.

| Sensors | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Connectivity | Binary sensor (connectivity) | Connected if device is connected |  |


## Control Mode

Wireless receivers and wired thermostats that report `controlMode` gain a read-only **Control Mode** diagnostic sensor on the physical device. The existing device poll picks up changes made in the Tado app. No extra requests are needed. The `interface_type` attribute contains the device’s own `thermInterfaceType` when supplied.

The settings are Gas boiler, Underfloor heating, Heat pump and Continuously on during heat demand. The last setting applies only while heat is requested. Heat pump describes a relay strategy and does not indicate a CK04 or current compressor activity. An unrecognised code appears as Other with a `raw_control_mode` attribute. A missing field makes an existing sensor unavailable.

## Tado Wireless Receiver X (EU, TR04)

Older versions could place an unassigned receiver under the room with the most devices. Correcting that association can change its default name and parent in Home Assistant. The serial-based device identifier stays the same. An old TR04 Child Lock entry may remain unavailable in the entity registry. The integration does not delete registry entries.

Blink Display: available under Configuration when the device advertises identification support.

| Sensors | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Connectivity | Binary sensor (connectivity) | Connected if device is connected |  |


## Tado Wired Smart Thermostat X (RU04 and RU05)

Connectivity is available; battery and temperature-related sensors depend on the returned device data. The common Blink Display configuration button applies when supported.

## Tado Wireless Receiver X (UK, PR04)

| Sensors | Type | Description | Version |
| :--- | :--- | :--- | :--- |
| Connectivity | Binary sensor (connectivity) | Connected if device is connected | |

The common Blink Display configuration button applies only if the API advertises support.

## Heat Pump Optimizer X (CK04)

See [heat pump monitoring](CONFIGURATION.md#heat-pump-monitoring) for setup and API costs.

**Connectivity** is the standard device binary sensor and works independently of heat pump monitoring. The device page also shows the model, serial number and firmware when supplied. Blink Display requires explicit device support.

Enabling monitoring for a single identified CK04 adds up to **20 read-only entities** (14 sensors and 6 binary sensors). On a fully supported installation, 17 start enabled and 3 start disabled. Connectivity is separate from these counts. Existing entity preferences are preserved. The available entities depend on the circuits, fields and efficiency support reported by Tado.

The table uses English entity names. The final column shows whether each entity starts enabled when first discovered. Monitoring itself defaults to off.

| Entity | Type | Reading or meaning | Enabled |
| --- | --- | --- | :---: |
| Heat Pump Power Consumption | Sensor | Instantaneous electrical power in W. Idle operation can still draw power. | Yes |
| Heat Pump Activity | Sensor | Current operation — Room Heating, Hot Water, Idle or Cooling. | Yes |
| Space Operation Mode | Sensor | Selected space conditioning mode. Heating can remain selected during hot water production. Attribute `raw_mode`. | Yes |
| Room Heating Activity | Sensor | Room heating activity reported by Tado (%). | Yes |
| Heating Scheduled Temperature | Sensor | Current scheduled space heating temperature (°C). | Yes |
| Heating Controller Setting | Sensor | Controller temperature (°C). Attributes include `power`, `minimum_temperature`, `maximum_temperature` and `temperature_step` when supplied. | Yes |
| Heating Standby Active | Binary sensor | On when space heating is in standby, including during hot water priority. | Yes |
| Room Feedback Mode | Sensor | Controller feedback method, such as AQUAREA Sync. Diagnostic attribute `room_guided_mode_active`. | No |
| Heating Overlay Active | Binary sensor | Temporary heating override. May include `overlay_setpoint` and `manual_control_termination`. | No |
| Heating Load Shifting Active | Binary sensor | Indicates active load shifting. May include `load_shifting_termination`. | Yes |
| Hot Water Temperature | Sensor | Measured cylinder temperature (°C), shown as Water Now in the app. | Yes |
| Hot Water Scheduled Temperature | Sensor | Current scheduled water temperature (°C), including a fallback block. | Yes |
| Hot Water Next Scheduled Temperature | Sensor | Scheduled water temperature (°C) for the following block. | Yes |
| Hot Water Next Schedule Change | Sensor | Start of the following water schedule block, displayed in local time. | Yes |
| Hot Water Heating Activity | Sensor | Hot water heating activity reported by Tado (%). | Yes |
| Hot Water Boost Active | Binary sensor | On during a hot water boost. | Yes |
| Hot Water Tank Fully Loaded | Binary sensor | On when Tado reports the tank fully loaded. | Yes |
| Hot Water Manual Off | Binary sensor | On when hot water is manually switched off. | No |
| Room Heating COP | Sensor | Room heating coefficient of performance (dimensionless). | Yes |
| Hot Water COP | Sensor | Domestic hot water coefficient of performance (dimensionless). | Yes |

The three scheduled temperature sensors can include `setpoint_type` and `value_type` attributes. For example, a hot water block can be TARGET or FALLBACK. The CK04 Hot Water Temperature sensor measures the water in the cylinder. The similarly named number entity on a supported conventional hot water installation controls a setpoint.

**Update intervals.** Power and activity share one request (default 1× the main interval). The 16 heating and water detail entities share another (default 5×). Details may lag an activity change and expire after twice their configured interval. A zero percentage and an off flag are valid readings. If there is no following block, its time and temperature are unavailable. Both COP sensors share a separate query approximately every six hours where supported.

### Interpreting the readings

Activity describes Tado’s current reported operation. Heating can be selected while the heat pump is idle. The activity sensor uses the internal values `heating`, `hot_water`, `idle` and `cooling`. Power uses the power device class and measurement state class. It is independent of the activity label.

The two main sensors use the same home-level response. No readings are attributed if multiple optimizers are present. Missing or invalid power is unavailable. A disconnected unit, failed read, disabled monitoring or expired observation also makes the corresponding readings unavailable. The local age limit is twice the configured heat pump interval, checked on updates and every 30 seconds while loaded. It measures time since retrieval. Tado may update the source measurement less often. These snapshots do not establish metering accuracy or cumulative energy use.

During hot water production, Space Operation Mode can remain Heating while Heating Standby Active is on. When the controller explicitly reports power OFF and a null temperature, Heating Controller Setting shows **Unknown** with the `power` attribute set to `OFF`. A fresh numeric setting restores the temperature. Missing, invalid or expired controller data makes the sensor unavailable.

**Panasonic Aquarea example.** On one installation using AQUAREA Sync, the heating schedule stayed at 20°C while controller settings of 15°C and 22°C corresponded to heating curve shifts of −5°C and +2°C in Panasonic’s app. The integration reports Tado’s controller value directly. It does not calculate a curve shift or a flow temperature. Other controllers may interpret this value differently. The Heating Optimization profile selected in the Tado app is separate.

The temperature of a schedule block can differ from the controller setting. Activity percentages do not establish compressor modulation. COP readings are dimensionless and correspond to the Care & Protect efficiency figures observed under This month. The API supplies no period label. Avoid deriving instantaneous thermal output from these averages. A missing COP is unavailable. Following a failed query, a previous result can remain visible for up to twelve hours from retrieval while details remain fresh.

API theoretical daily usage reports separate `heat_pump_calls_per_day` (state), `heat_pump_details_calls_per_day` and `heat_pump_cop_calls_per_day` contributions. When a pump is detected or monitoring is enabled, Coordinator Health exposes `heat_pump_count`, `heat_pump_polling`, `heat_pump_multiplier`, `heat_pump_details_polling`, `heat_pump_details_multiplier` and `heat_pump_efficiency_supported`.

---

# Climate attributes

In addition to standard climate properties (`hvac_modes`, `hvac_action`, `min_temp`, `max_temp`, `target_temp_step`, `current_temperature`, `temperature`) the climate entity associated with each room exposes the following additional attributes.

| Attribute | Values | Description | Version |
| :--- | :--- | :--- | :---: |
| `preset_modes` | schedule, home, away, auto | Standard climate entry |  |
| `current_humidity` | Percentage | The humidity reading |  |
| `heating_power` | 0-100 | The current heating power |  |
| `next_schedule_change` | date / time | When the next schedule change will occur | 1.0.0 |
| `next_schedule_temperature` |  | The temperature setting for the next schedule change | 1.0.0 |
| `manual_control_active` | true / false | false if the temperature control is being applied via a schedule |  |
| `manual_control_remaining_minutes` | Minutes or unavailable | Time remaining for a timed override, when available | 1.0.0 |
| `manual_control_type` | `MANUAL` / `TIMER` / `NEXT_TIME_BLOCK` | The type of manual control currently applied if `manual_control_active` is `true` |  |
| `open_window_detected` | true | `true` if a window open state is set |  |
| `open_window_ends_at` | date / time | Present if `open_window_detected` is `true` | 1.0.0 |
| `open_window_remaining_minutes` |  | Set if `open_window_detected` is `true` | 1.0.0 |



## Scope and compatibility

Room entity unique IDs and room actions are home-scoped; the same numeric room ID may occur in different Tado homes. The precise entity ID assigned by Home Assistant can vary for existing installations and user-renamed entities. Device and entity availability depends on the configured options, hardware, subscription and Tado API responses. For action parameters, see [ACTIONS.md](ACTIONS.md).


## Holiday Mode
The Tado X Home device provides a Holiday Mode switch, Holiday Status sensor (Off, Scheduled, Active, Ended), Holiday Start and Holiday End timestamp sensors, and Refresh Holiday Mode button. The switch enables any unexpired period without changing its dates; expired periods are replaced by seven days beginning immediately. Room and hot-water holiday settings are preserved. The status sensor includes stored settings as attributes. Automatic Holiday Mode polling is enabled or disabled independently for each Tado home. When enabled, periodic refreshes follow the coordinator’s supplementary polling cadence, determined by the main update interval multiplied by the configured supplementary multiplier (1×, 2×, 5× or 10×; default 5×). Holiday Mode is also refreshed on initial setup, through manual refreshes and actions, and at scheduled holiday start/end boundaries. These event-driven refreshes do not wait for the next supplementary poll.

### Holiday date presentation

The existing **Holiday Start** and **Holiday End** entities remain timestamp sensors for automations. Home Assistant may display these as relative dates. The additional **Holiday Start (Local)** and **Holiday End (Local)** text sensors display an absolute local date and time, for example `01 Nov 2026, 07:00`. Timestamp sensors also provide a `local_datetime` attribute.

When Holiday Mode is active, the hot-water API may report `HOLIDAY_MODE_OFF`. **Hot Water State** retains this diagnostic API value; **Hot Water Mode** displays Off. Holiday switches and refreshes trigger an additional home coordinator refresh to update the hot-water entities.

### Home schedule profile status

The **Schedule profile status** sensor belongs to the Tado X Home device and summarises the currently configured rooms in that home. If all rooms match the same profile, that profile name is shown; different recognised profiles give `Mixed`; if any room is `Custom`, the home reads `Custom` (taking precedence over `Mixed`). The sensor follows existing profile comparison updates and makes no additional Tado API requests. Rooms discovered after setup are excluded until an integration reload.

### Physical-device identification

A **Blink Display** configuration button is created for each physical Tado X device reporting `supportsIdentify: true` in the existing device-data response. Pressing it sends a single on-demand identification command; no extra periodic API calls or coordinator refreshes are performed. The button is associated with the physical device, not the room or home. Device support is determined by the API capability, not a fixed model allowlist.

### Coordinator Health

The home-level diagnostic sensor reports Initialising, Healthy, Healthy with warnings, Degraded, Stale, Error, Rate limited or Authentication required. Attributes show UTC refresh timestamps, duration, outcome, counters, in-progress status, failed optional datasets and error type. A local check every 30 seconds detects stale data after three main polling intervals (minimum 90 seconds), without API requests. The watchdog runs while the sensor is enabled and loaded. Cached rate-limited responses do not count as fresh updates. Healthy and Healthy with warnings indicate successful coordinator snapshots, not proof that Tado's underlying measurements have changed. Counters reset on reload.

Core readings can continue updating after an optional failure. Ordinary supplementary failures retain cached values (running times only within the same day). A failed heat pump state or details request clears the affected sample. COP has a separate cache and requires fresh details. Coordinator Health reports Degraded and identifies failed datasets until successful retrieval, disabling the feature or capability suspension. When Flow Temperature, conventional Hot Water, heat pump state or heat pump details reaches the endpoint-specific suspension rule described in [Configuration](CONFIGURATION.md#optional-capabilities-that-appear-unavailable), Coordinator Health lists that dataset separately and reports **Healthy with warnings** if core refreshes are successful and no active optional failure remains. The raw state for automations is `healthy_with_warnings`. Degraded takes precedence if another optional request fails; rate limiting, authentication required, staleness, error and initialisation retain their existing precedence. Disabling the last suspended option or succeeding after a reload/re-enablement removes the warning condition. Review automations that test only for `healthy` if suspended capabilities are acceptable. Loaded entities for the suspended feature are unavailable. Existing entity registry identities are retained. Without cached values, optional data use existing empty or unknown defaults. Authentication failures and HTTP 429 responses retain separate whole-update handling; cached rate-limited snapshots do not advance the fresh-update timestamp.

Coordinator Health also exposes `last_command_refresh_requested`, `last_command_refresh_completed`, `last_command_refresh_outcome` and `command_refresh_pending`. These describe the latest monitored post-command coordinator request, not confirmation that Tado has applied a command. A refresh already running when the request arrives does not resolve it; the next actual fetch that starts after the request does. Multiple requests may share a fetch. Outcomes are pending, success, degraded, error, rate_limited, authentication_required or cancelled. Healthy with warnings is a sensor state, not a command-refresh outcome: a successful core fetch with only suspended datasets still records success. A request that fails before a fetch completes is recorded as error; the original successful write is not treated as failed. Read-only refresh requests are not recorded as commands. No extra polling is introduced.

#### Coordinator Health attributes

| Attribute | Description |
|---|---|
| `last_successful_refresh` | UTC timestamp of last fresh successful core fetch |
| `last_attempted_refresh` | UTC timestamp of start of latest attempt |
| `last_refresh_duration_seconds` | Duration of latest completed attempt in seconds |
| `last_refresh_outcome` | Latest fetch outcome (initialising, success, error, rate_limited, authentication_required or cancelled) |
| `consecutive_failures` | Consecutive unsuccessful attempts, excluding cancellations |
| `successful_refreshes` | Number of successful core fetches, including degraded updates |
| `failed_refreshes` | Number of unsuccessful attempts, excluding cancellations |
| `failed_optional_datasets` | Mapping of failed optional datasets to exception types |
| `failed_optional_dataset_details` | Mapping of failed optional datasets to safe error categories and HTTP status codes (null if no status is available) |
| `suspended_optional_datasets` | Mapping of suspended datasets to reason (`endpoint_unavailable`) and HTTP status (404); excluded from operational failure status |
| `last_error_type` | Exception type for latest whole-update failure, or null |
| `polling_interval_seconds` | Current main polling interval |
| `staleness_threshold_seconds` | Greater of 90 seconds and three main polling intervals |
| `last_command_refresh_requested` | UTC timestamp of latest command refresh request |
| `last_command_refresh_completed` | UTC timestamp of resolution, or null while pending |
| `last_command_refresh_outcome` | Latest command refresh outcome (including pending and degraded) |
| `command_refresh_pending` | Whether a qualifying update is outstanding |
| `refresh_in_progress` | Whether an actual fetch is running |

#### Investigating differences from the Tado app

Before reloading the integration, open the affected Tado X Home device → Diagnostics → **Coordinator Health**, or locate its entity in Developer Tools → States to inspect all attributes. Record the home and room IDs, time, app temperature/target/heating demand and the matching HA states.

- If `last_successful_refresh` is old or the state is Stale, compare it with `last_attempted_refresh`, `refresh_in_progress`, and `staleness_threshold_seconds` to distinguish a stalled fetch from repeated failures.
- If Degraded, inspect `failed_optional_datasets` and `failed_optional_dataset_details`; core room readings should still be refreshed. A generic HTTP error is not proof that the selected feature is unsupported. If Error, Rate limited or Authentication required, examine `last_error_type`, `last_refresh_outcome` and failure counters.
- If Healthy with warnings, inspect `suspended_optional_datasets`: the indicated optional endpoint is not being polled even if its option is selected. Reload or disable and re-enable that option if you expect the feature to be available.
- After a command, compare the requested/completed timestamps and outcome. Pending indicates no qualifying update has resolved the request yet; success indicates a fetched snapshot, not proof of physical application.
- If Healthy or Healthy with warnings but core values differ, enable debug logging for `custom_components.tado_x.coordinator` and reproduce the problem. Compare the logged `Coordinator room snapshot` (home ID, room ID, temperature, target and demand) with the app and HA entities. Save refresh started/completed and command refresh messages before reloading, since counters reset on reload. Remove credentials and identifying information before sharing logs in an issue.

```yaml
logger:
  logs:
    custom_components.tado_x.coordinator: debug
```

Disable debug logging after collecting the evidence. Schedule comparisons use separate polling; use Refresh Schedule for schedule-only discrepancies. A healthy coordinator cannot rule out stale information supplied by Tado itself.

### OpenTherm hot-water setpoint

Where the existing DHW state response provides a finite numeric setpoint within valid numeric `setpointConstraints`, the home device gains **Hot Water Temperature** (`number`), using whole-degree Hops manual-control writes. Missing setpoint data at initial setup means a reload may be needed after capability becomes available. This feature does not introduce periodic API calls.

On homes exposing both a DHW setpoint and `thermInterfaceType: OPENTHERM`, new relay-style hot-water buttons and **Hot Water Mode** are disabled by default, while existing registered entities and explicit user settings are preserved. This is a conservative heuristic, not a universal relay-capability test. The Hot Water State sensor reports `MANUAL_ON` and `MANUAL_OFF` verbatim. These states have no verified equivalent in the relay-oriented Hot Water Mode selector.
