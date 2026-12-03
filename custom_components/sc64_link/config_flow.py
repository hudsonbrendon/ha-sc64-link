"""Config flow for the SummerCart64 Link integration: zeroconf discovery or the address by hand."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import SC64Link, SC64LinkError
from .const import DEFAULT_HOST, DOMAIN

DEFAULT_NAME = "SC64 Link"


class SC64LinkConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    _host: str
    _name: str = DEFAULT_NAME

    async def _status(self, host: str) -> dict[str, Any] | None:
        """The status of the Link at this address, None when it is not one or does not answer."""
        try:
            status = await SC64Link(async_get_clientsession(self.hass), host).status()
        except SC64LinkError:
            return None
        return status if status.get("id") else None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        host = DEFAULT_HOST
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").strip("/")
            if status := await self._status(host):
                await self.async_set_unique_id(str(status["id"]).lower())
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(title=status.get("name") or DEFAULT_NAME, data={CONF_HOST: host})
            errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST, default=host): str}),
            errors=errors,
        )

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        host = discovery_info.host
        if uid := discovery_info.properties.get("id"):
            # known already: only follow the address, without asking the Link anything
            await self.async_set_unique_id(uid.lower())
            self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        if not (status := await self._status(host)):
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(str(status["id"]).lower())
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._host = host
        self._name = status.get("name") or DEFAULT_NAME
        self.context["title_placeholders"] = {"name": self._name, "host": host}
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=self._name, data={CONF_HOST: self._host})
        self._set_confirm_only()
        return self.async_show_form(
            step_id="zeroconf_confirm",
            description_placeholders={"name": self._name, "host": self._host},
        )
