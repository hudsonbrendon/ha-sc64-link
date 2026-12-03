"""Event entity: fires once for each achievement unlocked."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SC64LinkConfigEntry
from .entity import SC64LinkEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SC64LinkAchievementEvent(entry.runtime_data, "achievement")])


class SC64LinkAchievementEvent(SC64LinkEntity, EventEntity):
    _attr_event_types = ["unlocked"]  # noqa: RUF012

    @callback
    def _handle_coordinator_update(self) -> None:
        # each unlock needs its own state write to be seen as an event of its own
        for unlock in self.coordinator.unlocks:
            self._trigger_event("unlocked", unlock)
            self.async_write_ha_state()
        if not self.coordinator.unlocks:
            super()._handle_coordinator_update()
