"""Config flow: Bluetooth discovery or pick a station seen nearby."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import callback

from .const import (
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    MAX_UPDATE_INTERVAL,
    MIN_UPDATE_INTERVAL,
    address_rotates,
    is_supported_name,
)


class AllpowersConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return AllpowersOptionsFlow()

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._devices: dict[str, BluetoothServiceInfoBleak] = {}
        self._same_name_entry: ConfigEntry | None = None

    def _address_in_use(self, address: str) -> bool:
        """An entry already connects to this address (it may have followed its station there)."""
        return any(
            entry.data.get(CONF_ADDRESS) == address
            for entry in self._async_current_entries(include_ignore=False)
        )

    def _same_name_entries(self, info: BluetoothServiceInfoBleak) -> list[ConfigEntry]:
        """Configured stations that are not connected and have the same name.

        A station that is connected does not advertise, so a same-name advertisement
        while the entry is connected is a second station.
        """
        entries = []
        for entry in self._async_current_entries(include_ignore=False):
            if entry.data.get(CONF_NAME) != info.name:
                continue
            device = getattr(entry, "runtime_data", None)
            if device is None or not device.connected:
                entries.append(entry)
        return entries

    def _followed_by_entry(self, info: BluetoothServiceInfoBleak) -> bool:
        """The running entry follows this station by itself: do not offer a duplicate.

        Only for addresses of the kind that changes after a reboot (see `address_rotates`).
        """
        return address_rotates(info.address) and any(
            address_rotates(entry.data.get(CONF_ADDRESS, "")) for entry in self._same_name_entries(info)
        )

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if self._address_in_use(discovery_info.address) or self._followed_by_entry(discovery_info):
            return self.async_abort(reason="already_configured")
        self._discovery = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name}
        if entries := self._same_name_entries(discovery_info):
            # Same name at another address, and the addresses are not of the kind that
            # changes: the same station, or a second one? Only the user can tell.
            self._same_name_entry = entries[0]
            return await self.async_step_same_name()
        return await self.async_step_bluetooth_confirm()

    async def async_step_same_name(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._discovery is not None and self._same_name_entry is not None
        return self.async_show_menu(
            step_id="same_name",
            menu_options=["move_entry", "bluetooth_confirm"],
            description_placeholders={
                "name": self._discovery.name,
                "address": self._discovery.address,
                "old_address": self._same_name_entry.data[CONF_ADDRESS],
            },
        )

    async def async_step_move_entry(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The user confirmed it is the configured station under a new address."""
        assert self._discovery is not None and self._same_name_entry is not None
        return self.async_update_reload_and_abort(
            self._same_name_entry,
            data_updates={CONF_ADDRESS: self._discovery.address},
            reason="address_updated",
        )

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._discovery is not None
        if user_input is not None:
            return self._create(self._discovery)
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={"name": self._discovery.name, "address": self._discovery.address},
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            info = self._devices[user_input[CONF_ADDRESS]]
            await self.async_set_unique_id(info.address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self._create(info)

        configured = self._async_current_ids(include_ignore=False)
        for info in async_discovered_service_info(self.hass, connectable=True):
            if (
                info.address in configured
                or not is_supported_name(info.name)
                or self._address_in_use(info.address)
                or self._followed_by_entry(info)
            ):
                continue
            self._devices[info.address] = info
        if not self._devices:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {address: f"{info.name} ({address})" for address, info in self._devices.items()}
                    )
                }
            ),
        )

    def _create(self, info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        return self.async_create_entry(
            title=info.name,
            data={CONF_ADDRESS: info.address, CONF_NAME: info.name},
        )


class AllpowersOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_UPDATE_INTERVAL, default=current): vol.All(
                        vol.Coerce(int), vol.Range(min=MIN_UPDATE_INTERVAL, max=MAX_UPDATE_INTERVAL)
                    )
                }
            ),
        )
