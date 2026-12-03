"""Polls the SC64 Link and works out what changed between two polls."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SC64Link, SC64LinkError
from .const import DOMAIN, FAILURES_BEFORE_UNAVAILABLE, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type SC64LinkConfigEntry = ConfigEntry[SC64LinkCoordinator]


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def unlock_payload(title: Any, description: Any, points: Any, badge: Any, game: Any) -> dict[str, Any]:
    return {
        "title": title or "",
        "description": description or "",
        "points": as_int(points),
        "badge": badge or None,
        "game": game or None,
    }


class SC64LinkCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    config_entry: SC64LinkConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SC64LinkConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.client = SC64Link(async_get_clientsession(hass), entry.data[CONF_HOST])
        self.achievements: list[dict[str, Any]] = []
        self.unlocks: list[dict[str, Any]] = []  # unlocked since the previous poll, oldest first
        self.last_unlock: dict[str, Any] = {}  # survives a restart of the Link
        self.boot_time: datetime | None = None
        self._achievements_key: tuple | None = None
        self._unlock_count: int | None = None
        self._failures = 0
        self._version: str | None = None

    @property
    def ra(self) -> dict[str, Any]:
        """The RetroAchievements part of the status."""
        return as_dict((self.data or {}).get("ra"))

    def set_ra(self, ra: dict[str, Any]) -> None:
        """Take the state the Link answered a command with, without waiting for the next poll."""
        self.unlocks = []
        self.async_set_updated_data({**(self.data or {}), "ra": ra})

    async def _async_update_data(self) -> dict[str, Any]:
        self.unlocks = []
        try:
            status = await self.client.status()
        except SC64LinkError as err:
            self._failures += 1
            if self.data is None or self._failures >= FAILURES_BEFORE_UNAVAILABLE:
                raise UpdateFailed(f"SC64 Link at {self.client.host} is not answering: {err}") from err
            return self.data
        self._failures = 0
        ra = as_dict(status.get("ra"))
        before = await self._update_achievements(ra)
        self._find_unlocks(ra, before)
        self._update_boot_time(status)
        self._update_device(status)
        return status

    async def _update_achievements(self, ra: dict[str, Any]) -> list[dict[str, Any]] | None:
        """Fetch the list when the game or the count changed; the list before, when it was of the same game."""
        key = (ra.get("game"), ra.get("game_id"), ra.get("unlocked"), ra.get("total"))
        if key == self._achievements_key:
            return None
        try:
            achievements = await self.client.achievements()
        except SC64LinkError as err:
            _LOGGER.debug("Achievement list not fetched, trying again on the next poll: %s", err)
            return None
        same_game = self._achievements_key is not None and self._achievements_key[:2] == key[:2]
        before = self.achievements if same_game else None
        self.achievements, self._achievements_key = achievements, key
        return before

    def _find_unlocks(self, ra: dict[str, Any], before: list[dict[str, Any]] | None) -> None:
        unlock = as_dict(ra.get("unlock"))
        game = ra.get("game")
        count = as_int(unlock.get("count"))
        previous, self._unlock_count = self._unlock_count, count
        latest = unlock_payload(unlock.get("title"), unlock.get("description"), unlock.get("points"), unlock.get("badge"), game)
        if latest["title"]:
            self.last_unlock = {**latest, "time": as_int(unlock.get("time")) or None}
        if previous is None or count == previous or not count:
            return  # the first poll only sets the baseline: those were unlocked before we were watching
        # A lower count means the Link restarted and is counting again from zero.
        new = count - previous if count > previous else count
        others: list[dict[str, Any]] = []
        if new > 1 and before is not None:
            # Several between two polls: the Link only describes the latest, the list tells the others.
            had = {item.get("t") for item in before if item.get("u")}
            others = [
                unlock_payload(item.get("t"), item.get("d"), item.get("p"), item.get("b"), game)
                for item in self.achievements
                if item.get("u") and item.get("t") not in had and item.get("t") != latest["title"]
            ][: new - 1]
        self.unlocks = [*others, latest]

    def _update_boot_time(self, status: dict[str, Any]) -> None:
        if "uptime" not in status:
            return
        boot = dt_util.utcnow().replace(microsecond=0) - timedelta(seconds=as_int(status["uptime"]))
        # The uptime is in whole seconds and the answer takes a while: keep the time while it only wobbles.
        if self.boot_time is None or abs((boot - self.boot_time).total_seconds()) > 15:
            self.boot_time = boot

    def _update_device(self, status: dict[str, Any]) -> None:
        version = status.get("version")
        if self._version and version and version != self._version:
            registry = dr.async_get(self.hass)
            for device in dr.async_entries_for_config_entry(registry, self.config_entry.entry_id):
                registry.async_update_device(device.id, sw_version=version)
        self._version = version or self._version
