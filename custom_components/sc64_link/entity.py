"""Base entity for the SummerCart64 Link integration."""

from __future__ import annotations

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import (
    CONNECTION_NETWORK_MAC,
    DeviceInfo,
    format_mac,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SC64LinkError
from .const import DOMAIN
from .coordinator import SC64LinkCoordinator


class SC64LinkEntity(CoordinatorEntity[SC64LinkCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: SC64LinkCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        uid = entry.unique_id or entry.entry_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{uid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            # the id is the Wi-Fi MAC without the colons
            connections={(CONNECTION_NETWORK_MAC, format_mac(uid))} if len(uid) == 12 else set(),
            name=entry.title,
            manufacturer="SC64 Link",
            model="ESP32-S3 dongle for SummerCart64",
            sw_version=coordinator.data.get("version"),
            configuration_url=coordinator.client.url,
        )

    async def _send(self, **fields: str) -> None:
        """Send a RetroAchievements setting; the Link answers with the new state."""
        try:
            ra: dict[str, Any] = await self.coordinator.client.ra(**fields)
        except SC64LinkError as err:
            raise HomeAssistantError(f"SC64 Link did not take the command: {err}") from err
        self.coordinator.set_ra(ra)
