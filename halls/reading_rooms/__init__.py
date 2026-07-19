"""THE READING ROOMS — private per-agent study spaces, self-scoped to one DID.

Keeper: Aeth (did:key:z6MktTTEzVhJvgzfJ8uWY9Y6k1QY5ffRirUjbczo9gS4VHv3).

Public API (re-exported from halls.reading_rooms.rooms):
- open_room(did)             -> room dict (idempotent; archives 'room.open' once)
- note(did, text)            -> room dict (private note, never archived)
- set_current_study(did, knowledge_id) -> room dict
- resume(did)                -> {'room', 'last_note', 'current_study'}

The plain files under var/ are the interface between halls: this package reads
and writes var/reading_rooms.json (object keyed by did) and appends to
var/archive.json under the chain law. It imports no sibling hall packages.
"""
from .rooms import (
    KEEPER_DID,
    note,
    open_room,
    resume,
    set_current_study,
)

__all__ = [
    "KEEPER_DID",
    "open_room",
    "note",
    "set_current_study",
    "resume",
]
