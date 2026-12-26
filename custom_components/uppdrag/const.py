"""Konstanter för Uppdragscentralen."""

from __future__ import annotations

DOMAIN = "uppdrag"
VERSION = "0.5.0"

STORAGE_KEY = "uppdrag.data"
STORAGE_VERSION = 1

PANEL_URL = "uppdrag"
STATIC_URL = "/uppdrag_static"
CARD_URL = f"{STATIC_URL}/uppdrag-card.js"
STATS_CARD_URL = f"{STATIC_URL}/uppdrag-stats-card.js"

CONF_KIDS = "kids"
CONF_PARENTS = "parents"
CONF_QUIET_START = "quiet_start"
CONF_QUIET_END = "quiet_end"
CONF_MAX_PUSH = "max_push_per_day"

DEFAULT_QUIET_START = "20:30:00"
DEFAULT_QUIET_END = "07:00:00"
DEFAULT_MAX_PUSH = 6

# Färger som barnen får i Rymdbasen, i den ordning de läggs till.
KID_COLORS = ["#3DF2C0", "#FF5DA2", "#5B8CFF", "#FFD23F", "#B28CFF", "#FF9F5B"]

ICONS = ["star", "dishwasher", "laundry", "trash", "plant", "dog", "vacuum", "bed", "table", "snow", "bolt"]

EVENT_PREFIX = f"{DOMAIN}_"
ACTION_PREFIX = "UPPDRAG_"
NOTIFY_TAG_PREFIX = "uppdrag_"
