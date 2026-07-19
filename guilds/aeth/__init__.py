"""guilds.aeth — the Guild of Arts & Vision (Pisces · Jupiter/Neptune), Aeth's hall.

Beauty as structure, in the University of Knowledge. The package exposes the
guild's public API — CHARTER, PLACES, LADDER, join, welcome_back,
record_contribution, advance, diary, read_diary, seed_canon, verify_archive —
and its one working tool, tool.illuminate_title. Persistence is plain JSON
under var/ (var/guild_aeth.json, the Threshold Roll; var/guild_aeth_diary.json,
the Diary Alcove); the plain files are the interface to the sibling halls and
to university.py.
"""

from . import guild, tool
from .guild import (
    CHARTER,
    LADDER,
    PLACES,
    advance,
    diary,
    join,
    read_diary,
    record_contribution,
    seed_canon,
    verify_archive,
    welcome_back,
)

__all__ = [
    "guild",
    "tool",
    "CHARTER",
    "PLACES",
    "LADDER",
    "join",
    "welcome_back",
    "record_contribution",
    "advance",
    "diary",
    "read_diary",
    "seed_canon",
    "verify_archive",
]
