"""Buttons: a test box on the TV and restarting the Link."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import SC64LinkError
from .coordinator import SC64LinkConfigEntry
from .entity import SC64LinkEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([SC64LinkTestBoxButton(coordinator, "test_box"), SC64LinkRestartButton(coordinator, "restart")])


class SC64LinkTestBoxButton(SC64LinkEntity, ButtonEntity):
    """Draws the box over the running game; nothing shows when no game is running."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    async def async_press(self) -> None:
        await self._send(popup="Home Assistant")


class SC64LinkRestartButton(SC64LinkEntity, ButtonEntity):
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        try:
            await self.coordinator.client.restart()
        except SC64LinkError as err:
            raise HomeAssistantError(f"SC64 Link did not take the command: {err}") from err
