"""Client for the local HTTP API of the SC64 Link (JSON, no authentication)."""

from __future__ import annotations

from typing import Any

import aiohttp

TIMEOUT = aiohttp.ClientTimeout(total=8)


class SC64LinkError(Exception):
    """The Link did not answer, or answered something unexpected."""


class SC64Link:
    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        self._session = session
        self.host = host
        self.url = f"http://{host}/"

    async def _request(self, method: str, path: str, kind: type, data: dict[str, str] | None = None) -> Any:
        try:
            async with self._session.request(method, self.url + path, data=data, timeout=TIMEOUT) as response:
                response.raise_for_status()
                result = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise SC64LinkError(str(err) or type(err).__name__) from err
        if not isinstance(result, kind):
            raise SC64LinkError(f"unexpected answer from {path}")
        return result

    async def status(self) -> dict[str, Any]:
        return await self._request("GET", "api/status", dict)

    async def achievements(self) -> list[dict[str, Any]]:
        """[{"u": unlocked, "p": points, "t": title, "d": description, "b": badge URL}] of the last game."""
        result = await self._request("GET", "api/achievements", list)
        return [item for item in result if isinstance(item, dict)]

    async def ra(self, **fields: str) -> dict[str, Any]:
        """Set enable=0|1, label=text or popup=text; answers with the "ra" object of the status."""
        return await self._request("POST", "api/ra", dict, fields)

    async def restart(self) -> None:
        await self._request("POST", "api/restart", dict, {"now": "1"})
