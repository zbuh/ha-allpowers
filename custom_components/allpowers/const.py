"""Constants."""

from __future__ import annotations

DOMAIN = "allpowers"
MANUFACTURER = "ALLPOWERS"

# Advertised names of supported stations (also listed in manifest.json).
LOCAL_NAME_PREFIXES = ("VOLIX", "AP S")

SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"

CONF_UPDATE_INTERVAL = "update_interval"
# The station notifies about twice a second; entities update at most this often (option).
DEFAULT_UPDATE_INTERVAL = 15
MIN_UPDATE_INTERVAL = 1
MAX_UPDATE_INTERVAL = 300
KEEPALIVE_SECONDS = 20  # status request period
WATCHDOG_SECONDS = 60  # reconnect when no valid frame arrives for this long
REMAINING_WINDOW_SECONDS = 600  # remaining time = median of the readings in this window
RETRY_MIN_SECONDS = 5
RETRY_MAX_SECONDS = 120
WAIT_ADVERTISEMENT_SECONDS = 60


# Models known to have no built-in light (the protocol does not say; the light bit just stays 0).
NO_LIGHT_PREFIXES = ("VOLIX P300",)

# Controls checked on real hardware, per model (prefix of the advertised name). Every other
# model is monitoring-only: a write frame meant for one layout could switch outputs or set
# flags on another. Add a model here only with the observed effect documented in the README.
VALIDATED_CONTROLS: dict[str, frozenset[str]] = {
    "VOLIX P300": frozenset({"ac_output", "dc_output", "eco_mode", "work_mode", "eco_shutdown"}),
}


def is_supported_name(name: str | None) -> bool:
    return bool(name) and name.startswith(LOCAL_NAME_PREFIXES)


def has_light(name: str) -> bool:
    return not name.startswith(NO_LIGHT_PREFIXES)


def validated_controls(name: str) -> frozenset[str]:
    """Controls that may be written on this model (empty: monitoring only)."""
    for prefix, keys in VALIDATED_CONTROLS.items():
        if name.startswith(prefix):
            return keys
    return frozenset()


def address_rotates(address: str) -> bool:
    """True for a resolvable private BLE address (top two bits 01), the kind that changes.

    The VOLIX P300 advertises one and comes back under a new one after a reboot. A station
    with any other kind of address keeps it, so the same name at another address is then
    more likely a second station (a neighbour's, for example) than the same one.
    """
    try:
        return int(address.split(":")[0], 16) >> 6 == 0b01
    except ValueError:
        return False
