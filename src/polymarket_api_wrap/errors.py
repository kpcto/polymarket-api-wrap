"""Error types raised by the Polymarket API wrapper."""

from __future__ import annotations

from typing import Any


class PolymarketAPIError(RuntimeError):
    """Raised when Polymarket returns an unsuccessful response."""

    def __init__(self, status_code: int, message: str, payload: Any | None = None) -> None:
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Polymarket API request failed with status {status_code}: {message}")
