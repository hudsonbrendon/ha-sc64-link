"""Binary sensors: the cartridge on the USB port and a game being tracked."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SC64LinkConfigEntry, SC64LinkCoordinator, as_dict
from .entity import SC64LinkEntity


@dataclass(frozen=True, kw_only=True)
class SC64LinkBinarySensorDescription(BinarySensorEntityDescription):
    value: Callable[[SC64LinkCoordinator], bool | None]


def _flag(data: dict, key: str) -> bool | None:
    return bool(data[key]) if key in data else None


BINARY_SENSORS: tuple[SC64LinkBinarySensorDescription, ...] = (
    SC64LinkBinarySensorDescription(
        key="cartridge",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: _flag(as_dict(c.data.get("cart")), "ready"),
    ),
    # a game is running and its achievements are being evaluated
    SC64LinkBinarySensorDescription(key="playing", value=lambda c: _flag(c.ra, "tracking")),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(SC64LinkBinarySensor(entry.runtime_data, description) for description in BINARY_SENSORS)


class SC64LinkBinarySensor(SC64LinkEntity, BinarySensorEntity):
    entity_description: SC64LinkBinarySensorDescription

    def __init__(self, coordinator: SC64LinkCoordinator, description: SC64LinkBinarySensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value(self.coordinator)
