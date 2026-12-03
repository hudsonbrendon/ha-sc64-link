"""Images: the icon of the game and the badge of the last achievement unlocked."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import SC64LinkConfigEntry, SC64LinkCoordinator
from .entity import SC64LinkEntity

IMAGES: dict[str, Callable[[SC64LinkCoordinator], str | None]] = {
    "game_icon": lambda c: c.ra.get("icon"),
    "last_badge": lambda c: c.last_unlock.get("badge"),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(SC64LinkImage(hass, entry.runtime_data, key) for key in IMAGES)


class SC64LinkImage(SC64LinkEntity, ImageEntity):
    """An image the Link only knows the address of; Home Assistant fetches it."""

    def __init__(self, hass: HomeAssistant, coordinator: SC64LinkCoordinator, key: str) -> None:
        SC64LinkEntity.__init__(self, coordinator, key)
        ImageEntity.__init__(self, hass)
        self._url = IMAGES[key]
        self._set_url()

    def _set_url(self) -> None:
        url = self._url(self.coordinator) or None
        if url != self._attr_image_url:
            self._attr_image_url = url
            self._cached_image = None
            self._attr_image_last_updated = dt_util.utcnow() if url else None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._set_url()
        super()._handle_coordinator_update()
