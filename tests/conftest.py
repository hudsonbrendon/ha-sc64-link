"""A fake SC64 Link: the answers of its HTTP API, as firmware 0.8.0 gives them."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.sc64_link.const import DOMAIN

HOST = "sc64link.local"
URL = f"http://{HOST}/"
UID = "aabbccddeeff"
BADGE = "https://media.example.org/Badge/250336.png"
ICON = "https://media.example.org/Images/056704.png"

STATUS: dict[str, Any] = {
    "name": "SC64 Link",
    "id": UID,
    "version": "0.8.0",
    "uptime": 63,
    "cart": {"ready": True, "firmware": "2.20.2"},
    "wifi": {"setup": False, "ssid": "example-network", "ip": "192.0.2.10", "rssi": -33, "host": HOST},
    "clock": True,
    "time": "2026-12-03 00:31",
    "bridge": {"port": 9064, "sessions": 5},
    "menu": -1,
    "memory": {"free": 134, "lowest": 87, "psram": 7094},
    "reset": 3,
    "ra": {
        "enabled": True,
        "user": "player",
        "login": 0,
        "tracking": True,
        "game": "Mario Kart 64",
        "unlocked": 2,
        "total": 72,
        "presence": "Karting as Mario on 50cc Luigi Raceway",
        "last_unlock": "",
        "label": "ACHIEVEMENT UNLOCKED",
        "game_id": 10078,
        "icon": ICON,
        "points": 6,
        "unlock": {"count": 0, "title": "", "description": "", "points": 0, "badge": "", "time": 0},
    },
    "log": "wifi: example-network, http://192.0.2.10/\n",
}
ACHIEVEMENTS = [
    {"u": True, "p": 3, "t": "First Race", "d": "Finish a race", "b": BADGE},
    {"u": True, "p": 3, "t": "Mushroom Cup", "d": "Win the Mushroom Cup", "b": BADGE},
    {"u": False, "p": 5, "t": "Flower Cup", "d": "Win the Flower Cup", "b": BADGE},
    {"u": False, "p": 10, "t": "Star Cup", "d": "Win the Star Cup", "b": BADGE},
]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations, mock_async_zeroconf):
    yield


class FakeLink:
    """Answers for the mocked HTTP session; change status/achievements and call serve()."""

    def __init__(self, mocker: AiohttpClientMocker) -> None:
        self.mocker = mocker
        self.status = deepcopy(STATUS)
        self.achievements = deepcopy(ACHIEVEMENTS)
        self.down = False
        self.serve()

    def serve(self) -> None:
        self.mocker.clear_requests()
        if self.down:
            self.mocker.get(URL + "api/status", exc=TimeoutError())
        else:
            self.mocker.get(URL + "api/status", json=self.status)
        self.mocker.get(URL + "api/achievements", json=self.achievements)
        self.mocker.post(URL + "api/ra", json=self.status.get("ra", {}))
        self.mocker.post(URL + "api/restart", json={"ok": True})

    def calls(self, path: str) -> list[Any]:
        """The form of each request made to this path so far."""
        return [call[2] for call in self.mocker.mock_calls if str(call[1]) == URL + path]

    def unlock(self, title: str, points: int = 5) -> None:
        ra = self.status["ra"]
        ra["unlocked"] += 1
        ra["points"] += points
        ra["unlock"] = {
            "count": ra["unlock"]["count"] + 1,
            "title": title,
            "description": f"About {title}",
            "points": points,
            "badge": BADGE,
            "time": 1796256000,
        }
        for item in self.achievements:
            if item["t"] == title:
                item["u"] = True
        self.serve()


@pytest.fixture
def link(aioclient_mock: AiohttpClientMocker) -> FakeLink:
    return FakeLink(aioclient_mock)


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="SC64 Link", unique_id=UID, data={CONF_HOST: HOST})
    entry.add_to_hass(hass)
    return entry
