"""Constants for the SummerCart64 Link integration."""

from datetime import timedelta

DOMAIN = "sc64_link"
DEFAULT_HOST = "sc64link.local"
SCAN_INTERVAL = timedelta(seconds=5)
# The Link serves one request at a time and is busy while a game loads: entities only
# become unavailable after this many polls in a row went unanswered.
FAILURES_BEFORE_UNAVAILABLE = 3
