"""Notify: a message drawn in a box on the TV, over the running game."""

from __future__ import annotations

from homeassistant.components.notify import NotifyEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SC64LinkConfigEntry
from .entity import SC64LinkEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SC64LinkTvNotify(entry.runtime_data, "tv")])


class SC64LinkTvNotify(SC64LinkEntity, NotifyEntity):
    async def async_send_message(self, message: str, title: str | None = None) -> None:
        # ponytail: one line of text is what the box has room for; the title is not used
        await self._send(popup=message)
