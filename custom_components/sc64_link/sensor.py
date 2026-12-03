"""Sensors: the game, what the player is doing, achievements and the health of the Link."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfInformation,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import SC64LinkConfigEntry, SC64LinkCoordinator, as_dict, as_int
from .entity import SC64LinkEntity

# esp_reset_reason(): 5, 6 and 7 are the three watchdogs
RESET_REASONS = {
    1: "power_on",
    2: "external",
    3: "software",
    4: "crash",
    5: "watchdog",
    6: "watchdog",
    7: "watchdog",
    8: "deep_sleep",
    9: "brownout",
}
# Attributes are limited to 16 kB and a set can have well over a hundred achievements:
# titles and points only, and the list stops here.
LIST_BUDGET = 12000


def _text(value: Any) -> str | None:
    return str(value) if value not in (None, "") else None


def _number(data: dict[str, Any], key: str) -> int | None:
    return as_int(data[key]) if key in data else None


def _progress(c: SC64LinkCoordinator) -> float | None:
    total = as_int(c.ra.get("total"))
    return round(100 * as_int(c.ra.get("unlocked")) / total, 1) if total else None


def _remaining(c: SC64LinkCoordinator) -> int | None:
    if "total" not in c.ra:
        return None
    return max(as_int(c.ra["total"]) - as_int(c.ra.get("unlocked")), 0)


def _achievement_list(c: SC64LinkCoordinator) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    size = 0
    for item in c.achievements:
        title = str(item.get("t") or "")
        size += len(title.encode()) + 48
        if size > LIST_BUDGET:
            break
        items.append({"title": title, "points": as_int(item.get("p")), "unlocked": bool(item.get("u"))})
    return {"game": _text(c.ra.get("game")), "achievements": items}


def _last_unlock(c: SC64LinkCoordinator) -> dict[str, Any]:
    return {key: c.last_unlock.get(key) for key in ("description", "points", "badge", "game", "time")}


@dataclass(frozen=True, kw_only=True)
class SC64LinkSensorDescription(SensorEntityDescription):
    value: Callable[[SC64LinkCoordinator], str | int | float | datetime | None]
    attributes: Callable[[SC64LinkCoordinator], dict[str, Any]] | None = None


SENSORS: tuple[SC64LinkSensorDescription, ...] = (
    SC64LinkSensorDescription(
        key="game",
        value=lambda c: _text(c.ra.get("game")),
        attributes=lambda c: {"game_id": as_int(c.ra.get("game_id")) or None, "icon": _text(c.ra.get("icon"))},
    ),
    SC64LinkSensorDescription(key="activity", value=lambda c: _text(c.ra.get("presence"))),
    SC64LinkSensorDescription(
        key="achievements_unlocked",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda c: _number(c.ra, "unlocked"),
    ),
    SC64LinkSensorDescription(
        key="achievements_total",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda c: _number(c.ra, "total"),
    ),
    SC64LinkSensorDescription(
        key="achievements_remaining",
        state_class=SensorStateClass.MEASUREMENT,
        value=_remaining,
        attributes=_achievement_list,
    ),
    SC64LinkSensorDescription(
        key="progress",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=_progress,
    ),
    SC64LinkSensorDescription(
        key="points",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda c: _number(c.ra, "points"),
    ),
    SC64LinkSensorDescription(
        key="last_achievement",
        value=lambda c: _text(c.last_unlock.get("title")),
        attributes=_last_unlock,
    ),
    SC64LinkSensorDescription(
        key="account",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: _text(c.ra.get("user")),
    ),
    SC64LinkSensorDescription(
        key="cartridge_firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: _text(as_dict(c.data.get("cart")).get("firmware")),
    ),
    SC64LinkSensorDescription(
        key="wifi_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        # 0 is what the Link reports while it is its own setup access point
        value=lambda c: as_int(as_dict(c.data.get("wifi")).get("rssi")) or None,
    ),
    SC64LinkSensorDescription(
        key="free_memory",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.KIBIBYTES,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: _number(as_dict(c.data.get("memory")), "free"),
        attributes=lambda c: {
            "lowest": _number(as_dict(c.data.get("memory")), "lowest"),
            "psram": _number(as_dict(c.data.get("memory")), "psram"),
        },
    ),
    SC64LinkSensorDescription(
        key="uptime",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: c.boot_time,
    ),
    SC64LinkSensorDescription(
        key="restart_reason",
        device_class=SensorDeviceClass.ENUM,
        options=[*dict.fromkeys(RESET_REASONS.values()), "other"],
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: RESET_REASONS.get(as_int(c.data["reset"]), "other") if "reset" in c.data else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: SC64LinkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        (SC64LinkLastAchievement if description.key == "last_achievement" else SC64LinkSensor)(coordinator, description)
        for description in SENSORS
    )


class SC64LinkSensor(SC64LinkEntity, SensorEntity):
    entity_description: SC64LinkSensorDescription
    # the list is long and only changes with an unlock, which the other sensors already record
    _unrecorded_attributes = frozenset({"achievements"})

    def __init__(self, coordinator: SC64LinkCoordinator, description: SC64LinkSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | datetime | None:
        return self.entity_description.value(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attributes = self.entity_description.attributes
        return attributes(self.coordinator) if attributes else None


class SC64LinkLastAchievement(SC64LinkSensor, RestoreEntity):
    """The Link forgets its last unlock when it restarts; Home Assistant does not."""

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if self.coordinator.last_unlock or last is None or last.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        self.coordinator.last_unlock = {"title": last.state, **{k: last.attributes.get(k) for k in _last_unlock(self.coordinator)}}
        self.async_write_ha_state()
