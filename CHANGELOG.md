# Changelog

## 0.4.1 (2026-12-28)

- **A station is no longer followed to a new Bluetooth address by its name alone.** The entry
  follows by itself only when both the old and the new address are of the kind that changes
  after a reboot (resolvable private, as on the VOLIX P300) and a single station advertises the
  name. In every other case the discovery asks: same station (the entry moves to the new
  address, entities keep their IDs) or another one (set up separately). Before, a neighbour's
  station of the same model could take over the entry while yours was off. Suggested in the HACS
  review (hacs/default#15388).

## 0.4.0 (2026-12-11)

- **Controls only on validated models.** The AC/DC/light/ECO switches and the work mode and ECO
  shutdown selects are created only for models validated on hardware (for now the VOLIX P300,
  firmware 1.0, without the light it does not have). Every other model is monitoring-only: no
  control entities (ones left by older versions are removed) and writes are refused before
  anything is sent. Requested in the HACS review (hacs/default#15388).
- README: per-model table of what was validated and the observed effect of each control.

## 0.3.5 (2026-11-19)

- **Input power** reads 0 W when the station is not charging. After a charge the VOLIX P300 (firmware 1.0)
  keeps sending the last charging power over Bluetooth (42-44 W, for hours) while its screen shows 0 W.
  "Charging" is taken from the remaining-time field: the station sends 5994 there only while charging.
  Diagnostics keep the raw value.
- The remaining-time window now restarts on that same charging state (it used input power > 0, which
  the stuck value kept true).

## 0.3.4 (2026-11-19)

- New sensor **Time to full charge** (minutes). The station sends it in the settings frame (bytes 9–10),
  not in the status frame.
- Both time fields read 5994 (99:54) when there is nothing to estimate. That value is now unknown:
  remaining time no longer shows 99.9 h while charging, and time to full is unknown while discharging.
- The remaining-time window restarts when charging stops, so it never mixes readings from before the charge.

## 0.3.3 (2026-11-19)

- **Remaining time** is now the median of the readings of the last 10 minutes (it restarts when the
  station starts or stops charging). The per-interval median of 0.3.2 removed single spikes but not
  the swing: the station's estimate drifts +-10 % over tens of seconds with a small load (26.7-30.9 h
  every 15 s on a VOLIX P300 at 5-6 W).

## 0.3.2 (2026-11-19)

- **Remaining time** is the median of the readings received during each update interval instead of
  the last one. The station divides its energy by the instantaneous load, so with a small load the
  value jumped +-150 min every few seconds (seen: 1476-2151 min within an hour at 5-6 W).
- Remaining time is shown in hours with one decimal (31.2 h) on new installs. Existing entities keep
  their unit: change it to hours in the entity settings. Statistics stay in minutes.

## 0.3.1 (2026-11-19)

- No light switch on models without a built-in light (the protocol does not say; known list, for now
  the VOLIX P300). A light switch created by 0.3.0 for such a model is removed automatically.
- Known P300 behaviour (firmware 1.0): after a charge the input power reported over Bluetooth can stay
  at its last value (seen: 44 W for 11 h with the screen at 0 W) until the station is unplugged. This
  is what the station sends; the integration reports it as is.

## 0.3.0 (2026-11-18)

- **Controls**: switches for AC output, DC output, light and ECO mode; selects for work mode
  (mute/standard/fast) and ECO shutdown time (1/2/4/6 h). Each command only succeeds once the
  station reports the new state (5 s), otherwise the action raises an error.
- Settings are written read-modify-write: every bit not being changed is copied from the latest
  settings frame.
- The read-only binary sensors (AC/DC/light/ECO) and the work-mode/ECO-time sensors are replaced by
  the switches and selects; delete the old entities from the entity list.

## 0.2.0 (2026-11-18)

- **Update interval option** (default 15 s, 1–300 s, *Configure* on the integration). The station
  notifies about twice a second; publishing every frame flooded the recorder with state changes.
  Connection changes are still shown immediately. Applies without a reload.

## 0.1.0 (2026-11-18)

First release, read-only.

- Bluetooth discovery of stations advertising `VOLIX*` or `AP S*`.
- Persistent BLE session through Home Assistant's Bluetooth stack (local adapters and
  ESPHome Bluetooth proxies), status request every 20 s, reconnect when no valid frame
  arrives for 60 s.
- Sensors: battery, input power, output power, remaining time; diagnostic work mode and
  ECO shutdown time.
- Binary sensors: AC output, DC output, light; diagnostic ECO mode and Bluetooth connection.
- Firmware/hardware versions on the device page; diagnostics with the last raw frames.
- Follows stations whose random BLE address changes after a reboot (matched by name).
