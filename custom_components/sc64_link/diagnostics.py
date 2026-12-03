"""Diagnostics for the SummerCart64 Link integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import SC64LinkConfigEntry

# the log names the network and the addresses too
TO_REDACT = {"host", "id", "ip", "log", "ssid", "unique_id", "user"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: SC64LinkConfigEntry) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "status": async_redact_data(coordinator.data, TO_REDACT),
        "achievements": len(coordinator.achievements),
        "last_update_success": coordinator.last_update_success,
    }
