"""Coordinator and entities against the fake Link."""

from __future__ import annotations

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.sc64_link.const import DOMAIN
from custom_components.sc64_link.diagnostics import async_get_config_entry_diagnostics

from .conftest import BADGE, ICON, UID


async def setup(hass: HomeAssistant, entry) -> None:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def poll(hass: HomeAssistant, freezer) -> None:
    freezer.tick(6)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def device(hass: HomeAssistant, entry) -> dr.DeviceEntry:
    (found,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return found


def state(hass: HomeAssistant, entry, platform: str, key: str):
    entity_id = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{UID}_{key}")
    assert entity_id, key
    return hass.states.get(entity_id)


async def test_entities(hass: HomeAssistant, link, entry) -> None:
    await setup(hass, entry)
    values = {
        key: state(hass, entry, "sensor", key).state
        for key in ("game", "activity", "achievements_unlocked", "achievements_total", "achievements_remaining",
                    "progress", "points", "last_achievement", "account", "cartridge_firmware", "wifi_signal",
                    "free_memory", "restart_reason")
    }
    assert values == {
        "game": "Mario Kart 64",
        "activity": "Karting as Mario on 50cc Luigi Raceway",
        "achievements_unlocked": "2",
        "achievements_total": "72",
        "achievements_remaining": "70",
        "progress": "2.8",
        "points": "6",
        "last_achievement": STATE_UNKNOWN,
        "account": "player",
        "cartridge_firmware": "2.20.2",
        "wifi_signal": "-33",
        "free_memory": "134",
        "restart_reason": "software",
    }
    assert state(hass, entry, "sensor", "uptime").state not in (STATE_UNKNOWN, STATE_UNAVAILABLE)
    listed = state(hass, entry, "sensor", "achievements_remaining").attributes["achievements"]
    assert listed[0] == {"title": "First Race", "points": 3, "unlocked": True}
    assert len(listed) == 4
    assert state(hass, entry, "binary_sensor", "cartridge").state == STATE_ON
    assert state(hass, entry, "binary_sensor", "playing").state == STATE_ON
    assert state(hass, entry, "switch", "achievements").state == STATE_ON
    assert state(hass, entry, "text", "label").state == "ACHIEVEMENT UNLOCKED"
    assert state(hass, entry, "event", "achievement").state == STATE_UNKNOWN
    assert state(hass, entry, "image", "game_icon").state != STATE_UNKNOWN
    assert state(hass, entry, "image", "last_badge").state == STATE_UNKNOWN
    assert entry.runtime_data.config_entry is entry

    link_device = device(hass, entry)
    assert link_device.identifiers == {(DOMAIN, UID)}
    assert link_device.connections == {(dr.CONNECTION_NETWORK_MAC, "aa:bb:cc:dd:ee:ff")}
    assert (link_device.manufacturer, link_device.sw_version) == ("SC64 Link", "0.8.0")
    assert link_device.configuration_url == "http://sc64link.local/"


async def test_unlock_fires_the_event_once(hass: HomeAssistant, link, entry, freezer) -> None:
    await setup(hass, entry)
    assert len(link.calls("api/achievements")) == 1
    await poll(hass, freezer)
    assert len(link.calls("api/achievements")) == 1  # nothing changed, nothing fetched

    link.unlock("Flower Cup")  # starts counting the requests again
    await poll(hass, freezer)
    event = state(hass, entry, "event", "achievement")
    assert event.state != STATE_UNKNOWN
    assert event.attributes["event_type"] == "unlocked"
    assert {key: event.attributes[key] for key in ("title", "description", "points", "badge", "game")} == {
        "title": "Flower Cup",
        "description": "About Flower Cup",
        "points": 5,
        "badge": BADGE,
        "game": "Mario Kart 64",
    }
    assert len(link.calls("api/achievements")) == 1
    last = state(hass, entry, "sensor", "last_achievement")
    assert last.state == "Flower Cup"
    assert last.attributes["badge"] == BADGE
    assert state(hass, entry, "sensor", "achievements_unlocked").state == "3"
    assert state(hass, entry, "image", "last_badge").state != STATE_UNKNOWN

    fired = event.state
    await poll(hass, freezer)
    assert state(hass, entry, "event", "achievement").state == fired  # same count: not fired again
    assert len(link.calls("api/achievements")) == 1


async def test_two_unlocks_between_polls(hass: HomeAssistant, link, entry, freezer) -> None:
    await setup(hass, entry)
    seen: list[str] = []
    entity_id = state(hass, entry, "event", "achievement").entity_id
    hass.bus.async_listen(
        "state_changed",
        lambda e: seen.append(e.data["new_state"].attributes.get("title")) if e.data["entity_id"] == entity_id else None,
    )
    link.unlock("Flower Cup")
    link.unlock("Star Cup", 10)
    await poll(hass, freezer)
    assert seen == ["Flower Cup", "Star Cup"]


async def test_link_restart_does_not_fire(hass: HomeAssistant, link, entry, freezer) -> None:
    await setup(hass, entry)
    link.unlock("Flower Cup")
    await poll(hass, freezer)
    fired = state(hass, entry, "event", "achievement").state
    link.status["ra"]["unlock"] = {"count": 0, "title": "", "description": "", "points": 0, "badge": "", "time": 0}
    link.status["version"] = "0.9.0"
    link.serve()
    await poll(hass, freezer)
    assert state(hass, entry, "event", "achievement").state == fired
    assert state(hass, entry, "sensor", "last_achievement").state == "Flower Cup"  # the Link forgot, we did not
    assert device(hass, entry).sw_version == "0.9.0"


async def test_unavailable_only_after_three_missed_polls(hass: HomeAssistant, link, entry, freezer) -> None:
    await setup(hass, entry)
    link.down = True
    link.serve()
    await poll(hass, freezer)
    await poll(hass, freezer)
    assert state(hass, entry, "sensor", "game").state == "Mario Kart 64"
    await poll(hass, freezer)
    assert state(hass, entry, "sensor", "game").state == STATE_UNAVAILABLE
    link.down = False
    link.serve()
    await poll(hass, freezer)
    assert state(hass, entry, "sensor", "game").state == "Mario Kart 64"


async def test_not_ready_when_down_at_setup(hass: HomeAssistant, link, entry) -> None:
    link.down = True
    link.serve()
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state.name == "SETUP_RETRY"


async def test_tolerates_missing_and_unknown_fields(hass: HomeAssistant, link, entry) -> None:
    link.status = {"id": UID, "something_new": {"a": 1}, "ra": {"tracking": False, "game": ""}}
    link.achievements = []
    link.serve()
    await setup(hass, entry)
    assert state(hass, entry, "sensor", "game").state == STATE_UNKNOWN
    assert state(hass, entry, "sensor", "progress").state == STATE_UNKNOWN
    assert state(hass, entry, "sensor", "wifi_signal").state == STATE_UNKNOWN
    assert state(hass, entry, "binary_sensor", "playing").state == STATE_OFF
    assert state(hass, entry, "binary_sensor", "cartridge").state == STATE_UNKNOWN
    assert state(hass, entry, "switch", "achievements").state == STATE_UNKNOWN


async def test_commands(hass: HomeAssistant, link, entry) -> None:
    await setup(hass, entry)

    async def call(domain: str, service: str, platform: str, key: str, **data) -> None:
        entity_id = state(hass, entry, platform, key).entity_id
        await hass.services.async_call(domain, service, {"entity_id": entity_id, **data}, blocking=True)

    link.status["ra"]["enabled"] = False  # what the Link answers the command with
    link.serve()
    await call("switch", "turn_off", "switch", "achievements")
    assert state(hass, entry, "switch", "achievements").state == STATE_OFF
    await call("text", "set_value", "text", "label", value="CONQUISTA")
    await call("button", "press", "button", "test_box")
    await call("notify", "send_message", "notify", "tv", message="Dinner is ready")
    assert link.calls("api/ra") == [{"enable": "0"}, {"label": "CONQUISTA"}, {"popup": "Home Assistant"}, {"popup": "Dinner is ready"}]
    await call("button", "press", "button", "restart")
    assert link.calls("api/restart") == [{"now": "1"}]


async def test_diagnostics_hide_the_network(hass: HomeAssistant, link, entry) -> None:
    await setup(hass, entry)
    text = str(await async_get_config_entry_diagnostics(hass, entry))
    for private in ("example-network", "192.0.2.10", "player", UID, "sc64link.local"):
        assert private not in text
    assert "Mario Kart 64" in text
    assert ICON in text
