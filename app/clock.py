"""Reference date for age edits. Tests replace this instead of reading today."""

from datetime import date, datetime, timezone
from typing import Protocol


class Clock(Protocol):
    def today(self) -> date:
        """Return the date used when a request omits referenceDate."""


class UtcClock:
    """Today in UTC, so the date does not depend on the server's local zone."""

    def today(self) -> date:
        return datetime.now(timezone.utc).date()
