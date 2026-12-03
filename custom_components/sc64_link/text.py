"""Text: the headline of the box drawn on the TV when an achievement unlocks."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SC64LinkConfigEntry
from .entity import SC64LinkEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SC64LinkLabelText(entry.runtime_data, "label")])


class SC64LinkLabelText(SC64LinkEntity, TextEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min = 1  # the Link ignores an empty label
    _attr_native_max = 33

    @property
    def native_value(self) -> str | None:
        label = self.coordinator.ra.get("label")
        return str(label) if label is not None else None

    async def async_set_value(self, value: str) -> None:
        await self._send(label=value)
