# Tado X Enhanced for Home Assistant

An independently maintained custom integration for controlling and monitoring **Tado X** systems in [Home Assistant](https://www.home-assistant.io/).

Tado X Enhanced builds on the original [Tado X integration by exabird](https://github.com/exabird/ha-tado-x) (version v1.8.11), adding multi-home support, Home and Away schedule management, reusable schedule profiles, domestic hot-water controls, richer room diagnostics and API quota forecasting.

> **Version:** 1.5.0. See [GitHub Releases](https://github.com/rleatherb/ha-tado-x-enhanced/releases) for available downloads. Some features depend on your Tado hardware, subscription and API responses. This is a cloud-based integration and is subject to Tado API limits. Code development and documentation assisted by AI.

**[Changelog](CHANGELOG.md)** · [Report an issue](https://github.com/rleatherb/ha-tado-x-enhanced/issues) · [Releases](https://github.com/rleatherb/ha-tado-x-enhanced/releases)

## Highlights

- **Multiple homes:** Configure more than one Tado home, with separate coordinators, home-scoped operations and profile storage. Rooms with the same numerical ID in different homes remain distinct.
- **Heating control:** Room thermostats, manual overrides, termination modes, open-window detection and home-wide heating quick actions. Ensures Home Assistant thermostat cards behave the same way as when temperature is changed on a Tado device.
- **Schedules:** Read and change Home schedules and Away settings; inspect next schedule changes, target temperatures and power states. Added `next_schedule_change`, `next_schedule_temperature`, and `next_schedule_power` sensors for each room.
- **Schedule profiles:** Save and restore **Normal**, **Alternative**, **Eco** and **Not in use** profiles per room or save and restore all rooms in a home in one operation, with separate home-wide defaults and factory fallbacks. As well as these four pre-defined schedule types, additional unlimited named profiles can also be added. A **Custom** state identifies schedules that do not match a saved profile.
- **Holiday mode:** Get and set Holiday mode (requires Tado Auto-Assist subscription)
- **Historic data:** Retrieve historic data for temperature, humidity and heating (requires Tado Auto-Assist subscription for days before today).
- **Hot water:** Where supported, view hot-water state, choose Schedule/Off/Boost and inspect boost or schedule-change timing; compatible OpenTherm systems expose hot-water temperature control.
- **Coordinator reliability:** Per-home health and command-refresh diagnostics, stale-data detection, optional dataset failure isolation and explicit warnings when unavailable capabilities are suspended.
- **Control Mode:** [Read the device’s heating strategy](docs/ENTITIES.md#control-mode) on supported receivers and wired thermostats.
- **Heat Pump Optimizer X:** Optional read-only monitoring of activity, power, heating, hot water schedules and efficiency for one CK04 per home. [See available entities](docs/ENTITIES.md#heat-pump-optimizer-x-ck04). [Check the API cost](docs/CONFIGURATION.md#heat-pump-monitoring) before enabling.
- **Physical devices:** Capability-driven Blink Display buttons and depleted battery reporting.
- **Open window status:** Open window expiry and remaining time available via `open_window_detected`, `open_window_ends_at`, and `open_window_remaining_minutes` climate attributes.
- **API monitoring:** Track quota limit, remaining calls, current usage, rolling observed daily usage and theoretical daily usage. Learn the approximate reset time from server-reported quota observations rather than assuming a fixed clock time.
- **Additional data:** Heating running time, weather, air comfort, mobile presence and Energy IQ actions where supported and enabled.
- **Authentication reliability:** Serialised token renewal, improved recovery from temporary authentication-server failures, and per-home debug logging for successful refreshes.
- **Five languages:** English, German, French, Italian and Spanish.

## Installation and replacement

**Read the [installation and migration guide](docs/INSTALLATION.md) before installing or replacing Tado X.** It covers Home Assistant **2026.11+ Marketplace**, older **HACS** installations, and manual recovery. Tado X Enhanced replaces Exabird's original integration because both use the same `tado_x` domain; they cannot operate side by side.

**Important — replacing the original Tado X can delete configuration entries, devices and entities. Make a complete, restorable Home Assistant backup before proceeding.** Marketplace displays two explicit **Delete and uninstall** warnings. In two maintainer tests on a disposable VirtualBox installation, recorded device IDs and user-renamed entity IDs were retained after installing Enhanced and reauthenticating; this is **not a guarantee** for other installations. The original configuration was removed and a new setup was required. Do not proceed unless you accept the risk and have verified a recovery path.

For a fresh installation on Home Assistant 2026.11+, open **Settings → Marketplace → ⋮ → Custom repositories → Add from link**, enter `https://github.com/rleatherb/ha-tado-x-enhanced`, install **Tado X Enhanced**, and complete setup. For existing installations, **do not use this short fresh-install procedure as migration instructions**; follow the full guide.

## Detailed documentation

- [Installation and migration](docs/INSTALLATION.md)
- [Configuration](docs/CONFIGURATION.md)
- [Schedules and schedule profiles](docs/SCHEDULES.md)
- [Actions reference](docs/ACTIONS.md)
- [Devices, entities and attributes](docs/ENTITIES.md)
- [Usage examples](docs/EXAMPLES.md)
- [Technical architecture](docs/ARCHITECTURE.md)

## Configuration

Each configured Tado home has its own options under **Settings → Devices & services → Tado X Enhanced → Configure**.

| Setting | Purpose |
| :--- | :--- |
| Auto-Assist subscription | Sets subscription-related defaults and feature availability assumptions. |
| Main update interval | General integration polling, in seconds (configuration range: 30–3600). |
| Automatically check for schedule changes | Enable periodic Home/Away schedule comparisons. Defaults to on for Auto-Assist and off otherwise, unless explicitly set. |
| Schedule check interval | Independent schedule polling interval: 900–86400 seconds (15 minutes–24 hours); default 3600 seconds. |
| Supplementary polling multiplier | 1×, 2×, 5× or 10× main interval; higher values reduce supplementary API requests (default 5×). |
| Automatically check for Holiday Mode changes | Enable periodic Holiday Mode polling at the supplementary interval. Defaults to enabled with Auto-Assist and disabled without it when not explicitly configured; existing saved choices are retained. |
| Weather | Enable weather data where available. |
| Mobile devices | Enable mobile presence/tracker data. |
| Air comfort | Enable air-comfort data. |
| Running times | Enable heating running-time data. |
| Flow temperature | Enable supported flow-temperature controls/data. |
| Hot water | Enable conventional hot-water functionality where supported. |
| [Heat pump monitoring](docs/CONFIGURATION.md#heat-pump-monitoring) | Optional for one identified CK04 per home. Off by default. Activity and power default to 1× the main interval and details to 5×. Supported COP readings refresh about every six hours. |

Polling settings can also be changed through `tado_x.set_polling_options`, without a restart. See [Configuration](docs/CONFIGURATION.md) for quota recommendations and the API usage sensors.

**API usage matters:** A complete automatic schedule check uses approximately **two API calls per room** (one Home schedule and one Away settings read). For 10 rooms, hourly checks would use approximately **480 requests per day** for this feature alone. Manual profile operations and the **Refresh Schedule** button remain available when automatic schedule checking is disabled.

## Devices and entities

Available entities vary with hardware, account capabilities and configuration.

| Device type | Main entities and controls |
| :--- | :--- |
| **Tado X Home** | Home ID; presence sensors/select; API quota, calls, current usage, estimated daily usage and reset time; home-wide heating buttons and schedule refresh/save/restore controls; supported hot-water sensors, mode selector and buttons; flow-temperature controls. |
| **Tado X Room** | Climate thermostat; temperature, humidity, heating power and running time; next schedule change, temperature and power; open-window/heating/override status; termination settings; save/restore profile selectors; **Refresh Schedule** button. |
| **Physical Tado X device** | Battery, device temperature, temperature offset, connection state, low-battery status, child lock (VA04 only) and a Blink Display action button to identify the physical device where supported. |
| **[Heat Pump Optimizer X (CK04)](docs/ENTITIES.md#heat-pump-optimizer-x-ck04)** | Connectivity plus up to 20 optional read-only entities covering electrical power, activity, heating settings and schedules, cylinder temperature, hot water status and both COP readings. |
| **Weather / air comfort / mobile** | Optional weather, comfort and presence entities. |

### Room schedule profiles

The four named profiles are **Normal**, **Alternative**, **Eco** and **Not in use**. Each profile can store the room's full Home weekly schedule **and** Away configuration (including Away temperature and preheating where supported).

A room-specific saved profile takes precedence over the home-wide default when restored normally. To apply the home-wide default to a room explicitly, use `tado_x.restore_schedule_profile_default` in **Developer Tools → Actions**; to save the room's current schedule as the home-wide default, use `tado_x.save_schedule_profile_default`. The corresponding device-page default selectors were removed. Saving or resetting a default does **not** immediately change active room schedules.

The integration initially captures the current room schedule as **Normal** if that room profile is missing. The home-level **Schedule profile status** sensor reports the common profile, `Mixed` for different recognised profiles, or `Custom` if any room is Custom. The **Custom** indication is based on the latest comparison; when automatic checks are off, use **Refresh Schedule** to detect changes made outside Home Assistant. Additional profile names can be created separately for each home.

**Saving home-wide room schedules** reads the current Home schedule and Away settings directly from Tado for each eligible room. There is no need to press **Refresh all room schedules** first; doing so would use additional API calls.

## Actions

The integration exposes **31 actions** under `tado_x` in **Developer Tools → Actions**:

| Category | Actions |
| :--- | :--- |
| Temperature and Energy IQ | `set_temperature_offset`, `add_meter_reading`, `set_eiq_tariff`, `set_climate_timer`, `set_climate_timer_home`, `set_hvac_mode_home` |
| Home and Away schedules | `refresh_schedule`, `refresh_schedule_home`, `get_schedule`, `set_schedule`, `get_away_schedule`, `set_away_schedule`, `set_away_schedule_home` |
| Polling configuration | `set_polling_options` |
| History and holiday mode | `get_day_report`, `get_holiday_mode`, `set_holiday_mode`, `get_running_times`, `get_room_running_time`, `get_home_running_time` |
| Physical devices | `identify_device` |
| Schedule profiles | `save_schedule_profile`, `restore_schedule_profile`, `save_schedule_profile_home`, `restore_schedule_profile_home`, `list_schedule_profiles`, `create_schedule_profile`, `delete_schedule_profile`, `save_schedule_profile_default`, `restore_schedule_profile_default`, `reset_schedule_default` |

See the [complete actions reference](docs/ACTIONS.md) for parameters and home/room targeting.

Example — set a temperature for 60 minutes:

```yaml
action: tado_x.set_climate_timer
data:
  entity_id: climate.living_room
  temperature: 21
  termination_type: TIMER
  duration: 60
```

For `MANUAL` and `NEXT_TIME_BLOCK`, specify the desired temperature and omit `duration`. The `entity_id` above is an example and must match your installation.

When more than one Tado home is configured, home-level actions require selecting the appropriate **Tado X Home device**; room actions are routed through their room climate entity. The five whole-home room actions process configured rooms sequentially and report individual failures. Rooms added after integration startup require an integration reload before they participate. Temperature action sliders support 0.1 °C increments.

## Climate attributes and diagnostics

Room climate entities may expose `manual_control_active`, `manual_control_type`, `manual_control_remaining_minutes`, `heating_power`, `next_schedule_change`, `next_schedule_temperature`, `open_window_detected`, `open_window_ends_at` and `open_window_remaining_minutes`, where data is available. The next scheduled power state is available as a separate sensor. `hvac_action` is a standard Home Assistant climate property and depends on available heating-state data.

The Restore schedule profile selector also exposes match information such as `match_status`, `matching_profiles`, `last_applied_profile` and `saved_profiles`.

### API usage estimates

- **API current usage** reports the proportion of the daily quota consumed.
- **API reset time** is estimated from a substantial drop in server-reported calls used. It can remain `unknown` until a reset has been observed.
- **API estimated daily usage** projects the current API request rate from a rolling **60-minute** window, allowing polling changes to be assessed much sooner. It can exceed **100%**. It displays `unknown` until at least 10 minutes of valid observations have accumulated after startup, a quota reset or a quota-counter correction. A full hour gives the most representative estimate.

These calculations do not require additional API calls. They are estimates, not guarantees of Tado's future quota behaviour. Do not assume separate home sensors represent separate quota pools without verifying account-level reporting.

### Holiday Mode

The Tado X Home device has Holiday Mode, Holiday Status, Holiday Start, Holiday End and Refresh Holiday Mode entities. An expired holiday switched on through Home Assistant is rescheduled to start immediately for seven days. Explicit dates in `tado_x.set_holiday_mode` remain unchanged. Holiday Mode is polled at the configured supplementary interval when automatic Holiday Mode checking is enabled. This uses the main polling interval multiplied by the supplementary polling multiplier (default 5×), independently of room schedule checking. Initial, manual, action-triggered and holiday-boundary refreshes remain available regardless of the periodic polling setting.

### Holiday date display and hot-water states

The Home device provides **Holiday Start (Local)** and **Holiday End (Local)**, displaying absolute local dates and times. The original timestamp entities remain unchanged for automations. During active holidays, `HOLIDAY_MODE_OFF` is recognised as a hot-water state and shown as Off by the Hot Water Mode selector. Holiday changes refresh hot-water state promptly.

**Known Tado behaviour:** After cancelling Holiday Mode, Tado may leave domestic hot water Off instead of restoring Schedule, including when the holiday was controlled entirely in the Tado app. Tado X Enhanced reports the API state and does not automatically restore Schedule. If necessary, restore Schedule manually.

This appears to be a bug in the current Tado implementation that is found if you have water heating set to Scheduled, with Off when Away, and Holiday Mode is set while the status is Away. On ending Holiday Mode, the Hot Water status reverts to permanently Off rather than Scheduled.

The following automation example can be used to ensure that Hot Water Mode is always reset to Scheduled whenever Holiday Mode ends (replace `sensor.home_holiday_status` and `select.home_hot_water_mode` with the settings for your Tado home).

```yaml
alias: Restore hot water schedule mode when holiday mode ends
description: ''
triggers:
  - trigger: state
    entity_id:
      - sensor.home_holiday_status
    to:
      - ended
      - 'off'
    id: Holiday Status Ended
conditions: []
actions:
  - choose:
      - conditions:
          - condition: trigger
            id:
              - Holiday Status Ended
        sequence:
          - delay:
              hours: 0
              minutes: 1
              seconds: 0
              milliseconds: 0
          - action: select.select_option
            metadata: {}
            target:
              entity_id: select.home_hot_water_mode
            data:
              option: SCHEDULE
mode: queued
max: 10

```


### API usage projections

The existing **API estimated daily usage** sensor extrapolates observed consumption over the last 60 minutes (provisional after 10 minutes). For slow polling, this can miss infrequent requests or temporarily overstate their contribution. Its freshness tolerance follows the configured main polling interval. The **API theoretical daily usage** sensor immediately projects the periodic request workload from current main, supplementary, heat pump and schedule settings and room count, with a per-category calls/day breakdown in attributes. Neither sensor makes extra API calls. The theoretical model excludes unpredictable activity and is not a guaranteed upper bound.

### Whole-home actions

Five actions apply to all configured rooms of one selected Tado home: `set_climate_timer_home`, `set_hvac_mode_home`, `set_away_schedule_home`, `save_schedule_profile_home`, and `restore_schedule_profile_home`. Profile names are home-wide; saved schedules remain per-room. Operations continue after individual failures and report partial results. **Reload the integration after adding a new Tado room** before using whole-home actions on that room. The home device also exposes a Schedule profile status sensor (common profile name, `Mixed` or `Custom`). Temperature sliders use 0.1 °C increments. See [Action documentation](docs/ACTIONS.md).

### Historical heating durations

When Running Times is enabled, each room and home has a **Heating Time Today** sensor in hours (two decimal places). The home value comes from Minder's home summary rather than adding room durations. Room devices also expose a **Tado Room ID** diagnostic sensor. Three read-only actions, `tado_x.get_running_times`, `tado_x.get_room_running_time` and `tado_x.get_home_running_time`, retrieve historical Minder durations on demand. The detailed action includes room names and the raw response. These actions make one additional API request only when invoked, and can be used with `response_variable` to populate user-created Home Assistant historical sensors. See [Actions](docs/ACTIONS.md).

### Identify a physical device

Supported physical Tado X devices expose a **Blink Display** button when the device advertises `supportsIdentify`. The `tado_x.identify_device` action provides the same function using a physical Home Assistant device selector. Identification sends one on-demand Tado GraphQL request and does not trigger additional polling. The physical response depends on the device.

### Coordinator health and OpenTherm

Coordinator Health identifies failed optional datasets, with error categories and HTTP status codes where available. Ordinary failed supplementary reads respect the configured polling multiplier. Polling for each Flow Temperature, conventional Hot Water, heat pump state or heat pump details endpoint is suspended per home after two consecutive HTTP 404 responses before a successful read in the current session; the saved option remains selected, suspended datasets are shown separately in Coordinator Health, and routine API usage estimates exclude them. The coordinator reports **Healthy with warnings** (`healthy_with_warnings`) when core updates are successful and no active optional failure remains, but one or more selected datasets are suspended. Healthy indicates there are no such warnings. Automations checking specifically for Healthy may need to account for the additional state. Reload or disable and re-enable the option to retry. Other errors keep normal retry behaviour. See [Entities](docs/ENTITIES.md#coordinator-health) for health diagnostics and [OpenTherm hot-water setpoint](docs/ENTITIES.md#opentherm-hot-water-setpoint) for capability-dependent temperature control and relay-control limitations.

## Compatibility and limitations

- This is a **cloud-polling** integration; a working Tado account and internet connection are required.
- Some functionality requires compatible hardware, enabled options, or Tado Auto-Assist/API access.
- Tado's API is not controlled by this project and may change or impose request limits.
- Multiple homes are supported, but verify service targeting and quota reporting when configuring more than one home.
- The minimum supported Home Assistant release has **not yet been established by testing**. Do not infer compatibility solely from the manifest version.
- The original `1.0.0` release was validated on a separate Home Assistant test installation, including a HACS handover from the original Exabird integration. Version `1.1.0` passed regression testing, including Home Assistant 2026.11 climate compatibility checks. For `1.1.1`, the maintainer confirmed that the Holiday Mode date-update correction works against the live Tado API. For `1.1.2`, automatic token refresh and credential persistence were confirmed for both homes; live authentication failure recovery and a complete regression run have not been verified. For v1.2.0, the maintainer confirmed polling, options and action behaviour, API monitoring, and seven functional regression checks across the available homes. For v1.3.0, the maintainer reported successful Home Assistant tests of the whole-home actions, home profile status and temperature selectors; the Marketplace replacement procedure was repeated twice in a disposable VirtualBox environment, with four recorded device IDs and five renamed entity IDs retained. This is not a guarantee of preservation on other systems. The updated Holiday Mode polling default has static regression coverage but no separately reported live verification. Flow Temperature was not available for live testing. Upgrade compatibility with every earlier installation and Home Assistant release has not been established.

- **Version 1.4.0 validation:** The maintainer reported successful live tests of schedule controls, heating durations, device identification, coordinator diagnostics and command refreshes, and all ten combined-system checks on two non-OpenTherm homes. OpenTherm setpoint operation was reported working by an external tester; the latest relay-control default-disablement behaviour has not been confirmed on OpenTherm hardware. Physical battery depletion and mobile device monitoring were not live-tested. Exceptional API failure conditions have simulated coverage. The root cause of [issue #16](https://github.com/rleatherb/ha-tado-x-enhanced/issues/16) remains unconfirmed.

- **Version 1.4.1 maintenance validation:** Live testing of supplementary failure diagnostics, Flow Temperature suspension on an installation without that capability, warning logging, recovery by option toggling, API projections and two-home isolation succeeded. Automated regression tests cover retry timing, date rollover, supported and unavailable Hot Water/Flow Temperature paths, interrupted attempts, reload state, entity availability and Coordinator Health state precedence. Unsupported Hot Water and supported Flow Temperature control are not established by the maintainer's live tests.

- **Heat pump validation:** A contributor tested the [CK04 monitoring entities](docs/ENTITIES.md#heat-pump-optimizer-x-ck04) for several days on one Panasonic Aquarea installation. Testing covered heating, standby, scheduled hot water, COP and reloads. Cooling, other manufacturers and every possible override state have not been verified. Power readings come from Tado and do not establish independent metering accuracy.

## Releases and changes

See **[CHANGELOG.md](CHANGELOG.md)** and [CONTRIBUTING.md](CONTRIBUTING.md) for the initial feature set, compatibility notes and all future release changes. Versioning follows [Semantic Versioning](https://semver.org/).

## Issues and contributions

Please use [GitHub Issues](https://github.com/rleatherb/ha-tado-x-enhanced/issues) for reproducible bugs and feature requests. Include your Home Assistant version, integration version, relevant entity type and redacted debug logs. **Never post access tokens, refresh tokens or other account credentials.**

## Credits and licence

Tado X Enhanced is an **independently maintained derivative** of the original [ha-tado-x project by Exabird](https://github.com/exabird/ha-tado-x). The original integration and its contributors are acknowledged with thanks. This project is independently maintained and is not affiliated with or endorsed by Tado or the original maintainer.

This project is distributed under the **[MIT License](LICENSE)**. The licence file preserves the original copyright notice and identifies the subsequent enhancements:

- **Copyright (c) 2025 Exabird** — original integration.
- **Copyright (c) 2026 Robin Leatherbarrow** — subsequent modifications and enhancements.

The MIT licence permits use, modification and redistribution subject to retention of the required copyright and permission notices. See the complete [LICENSE](LICENSE) file for its terms and warranty disclaimer.

Hot-water temperature control builds on [upstream PR #74 by lchovanec](https://github.com/exabird/ha-tado-x/pull/74), with integration testing and feedback from [@gmagniez](https://github.com/gmagniez). Depleted-battery handling addresses [upstream issue #72](https://github.com/exabird/ha-tado-x/issues/72) and [PR #87 by @Somberland](https://github.com/exabird/ha-tado-x/pull/87).

Thanks to [Huub (@homaadegroot)](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20#issuecomment-8119285940) for the feature request, diagnostic comparisons and multi-day Panasonic Aquarea testing, to [Felix (@Head)](https://github.com/Head/ha-tado-x) for the heat pump API and efficiency query examples, and to [@donalfenwick](https://github.com/exabird/ha-tado-x/pull/66) for the Control Mode proposal.

Project maintenance and GitHub code ownership: [@rleatherb](https://github.com/rleatherb).
