"""Switch: RetroAchievements on or off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SC64LinkConfigEntry
from .entity import SC64LinkEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SC64LinkAchievementsSwitch(entry.runtime_data, "achievements")])


class SC64LinkAchievementsSwitch(SC64LinkEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        ra = self.coordinator.ra
        return bool(ra["enabled"]) if "enabled" in ra else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._send(enable="1")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._send(enable="0")
