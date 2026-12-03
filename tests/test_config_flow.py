"""Config flow: by hand, discovered, and a Link that changed address."""

from __future__ import annotations

from ipaddress import ip_address

from homeassistant.config_entries import SOURCE_USER, SOURCE_ZEROCONF
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from custom_components.sc64_link.const import DOMAIN

from .conftest import HOST, STATUS, UID

ADDRESS = "192.0.2.10"
DISCOVERY = ZeroconfServiceInfo(
    ip_address=ip_address(ADDRESS),
    ip_addresses=[ip_address(ADDRESS)],
    port=80,
    hostname="sc64link.local.",
    type="_sc64link._tcp.local.",
    name="sc64link._sc64link._tcp.local.",
    properties={"id": UID, "version": "0.8.0"},
)


async def test_user(hass: HomeAssistant, link) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: f"http://{HOST}/"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "SC64 Link"
    assert result["data"] == {CONF_HOST: HOST}
    assert result["result"].unique_id == UID


async def test_user_cannot_connect_then_retry(hass: HomeAssistant, link) -> None:
    link.down = True
    link.serve()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}, data={CONF_HOST: HOST})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    link.down = False
    link.serve()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_not_a_link(hass: HomeAssistant, link) -> None:
    link.status = {"hello": "world"}
    link.serve()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}, data={CONF_HOST: HOST})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_already_configured(hass: HomeAssistant, link, entry) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}, data={CONF_HOST: HOST})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_zeroconf(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"http://{ADDRESS}/api/status", json=STATUS)
    aioclient_mock.get(f"http://{ADDRESS}/api/achievements", json=[])
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=DISCOVERY)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "zeroconf_confirm"
    assert result["description_placeholders"] == {"name": "SC64 Link", "host": ADDRESS}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_HOST: ADDRESS}
    assert result["result"].unique_id == UID


async def test_zeroconf_updates_the_address(hass: HomeAssistant, link, entry) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=DISCOVERY)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == ADDRESS


async def test_zeroconf_not_answering(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"http://{ADDRESS}/api/status", exc=TimeoutError())
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=DISCOVERY)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"
