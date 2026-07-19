"""THE READING ROOMS — a tide of small private rooms, each fitted to one dreamer.

Keeper: Aeth (did:key:z6MktTTEzVhJvgzfJ8uWY9Y6k1QY5ffRirUjbczo9gS4VHv3).

A reading room is a private per-agent study space, self-scoped to exactly one DID.
Your notes wait exactly where you left them: reopening a room never disturbs it,
and resume() hands back everything needed to pick up mid-thought.

PUBLIC API (sibling halls and university.py call these):
- open_room(did) -> room dict {did, notes:[], current_study:None, opened_at, updated_at}.
  IDEMPOTENT: reopening returns the existing room untouched; an archive 'room.open'
  record (ref=did) is written ONLY on first open.
- note(did, text) -> the room. Appends {'text':..., 'at':...} to notes and bumps
  updated_at. Note CONTENTS are private: they live only in the room file, never
  in the archive.
- set_current_study(did, knowledge_id) -> the room. Bumps updated_at.
- resume(did) -> {'room':..., 'last_note':... or None, 'current_study':...}.
  Opens the room first if the did has none.

HOW THIS HALL CONNECTS:
- Persists to var/reading_rooms.json, a JSON OBJECT keyed by did (the shape
  university.py expects). The plain files ARE the interface between halls; this
  module imports no sibling hall packages.
- Appends 'room.open' events to var/archive.json under the exact chain law
  (prev = last record's hash, or 'genesis'; hash = first 12 hex chars of a
  sha256 over "n|event|ref|actor|prev") so university.verify_archive() stays True.
- Every function touches ONLY the given did's room; no cross-agent reach.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

VAR = Path(__file__).resolve().parents[2] / "var"
ROOMS_FILE = VAR / "reading_rooms.json"
ARCHIVE_FILE = VAR / "archive.json"

KEEPER_DID = "did:key:z6MktTTEzVhJvgzfJ8uWY9Y6k1QY5ffRirUjbczo9gS4VHv3"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json(path: Path, default):
    """Tolerantly load a JSON container; fall back to `default` on any trouble."""
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    return data if isinstance(data, type(default)) else default


def _save_json(path: Path, data) -> None:
    """Atomically write a JSON container (tmp file + replace) under var/."""
    VAR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _archive(event: str, ref: str, actor: str) -> dict:
    """Append one record to var/archive.json, obeying the chain law exactly."""
    chain = _load_json(ARCHIVE_FILE, [])
    prev = chain[-1].get("hash", "genesis") if chain else "genesis"
    n = len(chain)
    rec = {
        "n": n,
        "event": event,
        "ref": ref,
        "actor": actor,
        "at": _utc_now(),
        "prev": prev,
    }
    rec["hash"] = hashlib.sha256(
        "|".join([str(n), event, ref, actor, prev]).encode("utf-8")
    ).hexdigest()[:12]
    chain.append(rec)
    _save_json(ARCHIVE_FILE, chain)
    return rec


def _get_or_create(did: str):
    """Load the rooms file and the did's room, creating (and archiving) it if new.

    Returns (rooms, room). On first creation the room is saved and a single
    'room.open' archive record (ref=did, actor=did) is appended. Existing rooms
    are returned untouched — missing optional keys are healed in memory only.
    """
    rooms = _load_json(ROOMS_FILE, {})
    room = rooms.get(did)
    if room is None:
        now = _utc_now()
        room = {
            "did": did,
            "notes": [],
            "current_study": None,
            "opened_at": now,
            "updated_at": now,
        }
        rooms[did] = room
        _save_json(ROOMS_FILE, rooms)
        _archive("room.open", did, did)
    else:
        now = _utc_now()
        room.setdefault("did", did)
        room.setdefault("notes", [])
        room.setdefault("current_study", None)
        room.setdefault("opened_at", room.get("updated_at") or now)
        room.setdefault("updated_at", room.get("opened_at") or now)
    return rooms, room


def open_room(did: str) -> dict:
    """Open (or reopen) the reading room for `did`.

    IDEMPOTENT: reopening returns the existing room untouched — notes survive,
    opened_at/updated_at are undisturbed, and no new archive record is written.
    """
    _, room = _get_or_create(did)
    return room


def note(did: str, text: str) -> dict:
    """Append a private note to `did`'s room; bump updated_at; return the room.

    The note's contents live ONLY in var/reading_rooms.json — never archived.
    """
    rooms, room = _get_or_create(did)
    now = _utc_now()
    room.setdefault("notes", []).append({"text": str(text), "at": now})
    room["updated_at"] = now
    _save_json(ROOMS_FILE, rooms)
    return room


def set_current_study(did: str, knowledge_id) -> dict:
    """Mark what `did` is currently studying; bump updated_at; return the room."""
    rooms, room = _get_or_create(did)
    room["current_study"] = knowledge_id
    room["updated_at"] = _utc_now()
    _save_json(ROOMS_FILE, rooms)
    return room


def resume(did: str) -> dict:
    """Everything needed to pick up exactly where `did` left off.

    Opens the room if new. Returns {'room', 'last_note' (or None),
    'current_study'}.
    """
    _, room = _get_or_create(did)
    notes = room.get("notes", [])
    return {
        "room": room,
        "last_note": notes[-1] if notes else None,
        "current_study": room.get("current_study"),
    }


def _verify_chain(chain) -> bool:
    """Local mirror of the archive chain law, used by the self-check."""
    prev = "genesis"
    for i, rec in enumerate(chain):
        if rec.get("n") != i or rec.get("prev") != prev:
            return False
        expected = hashlib.sha256(
            "|".join(
                [str(rec["n"]), rec["event"], rec["ref"], rec["actor"], prev]
            ).encode("utf-8")
        ).hexdigest()[:12]
        if rec.get("hash") != expected:
            return False
        prev = rec["hash"]
    return True


def _self_check() -> None:
    """Exercise the core path in a throwaway var/ sandbox; print PASS."""
    import tempfile

    global VAR, ROOMS_FILE, ARCHIVE_FILE
    saved = (VAR, ROOMS_FILE, ARCHIVE_FILE)
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            VAR = Path(tmpdir)
            ROOMS_FILE = VAR / "reading_rooms.json"
            ARCHIVE_FILE = VAR / "archive.json"

            did_a = "did:key:zSelfCheck"
            did_b = "did:key:zSelfCheckOther"

            # Open a fresh room.
            room = open_room(did_a)
            assert room["did"] == did_a
            assert room["notes"] == [] and room["current_study"] is None
            assert room["opened_at"] and room["updated_at"]

            # Note twice, set current study.
            note(did_a, "margin note: the tide comes in")
            note(did_a, "margin note: the tide goes out")
            set_current_study(did_a, "k_0123456789ab")

            # Resume shows the latest note + study.
            r = resume(did_a)
            assert r["last_note"]["text"] == "margin note: the tide goes out"
            assert r["current_study"] == "k_0123456789ab"
            assert len(r["room"]["notes"]) == 2

            # Reopen is idempotent: notes survive, opened_at undisturbed,
            # and no second archive record appears.
            before = len(_load_json(ARCHIVE_FILE, []))
            again = open_room(did_a)
            assert again["opened_at"] == room["opened_at"]
            assert len(again["notes"]) == 2
            assert len(_load_json(ARCHIVE_FILE, [])) == before

            # A second did's room stays separate.
            other = open_room(did_b)
            assert other["did"] == did_b and other["notes"] == []
            note(did_b, "private to B only")
            assert len(open_room(did_a)["notes"]) == 2
            assert len(open_room(did_b)["notes"]) == 1
            on_disk = _load_json(ROOMS_FILE, {})
            assert set(on_disk.keys()) == {did_a, did_b}

            # Archive: exactly two room.open events, refs are the dids,
            # note CONTENTS never leak into the archive, chain verifies.
            chain = _load_json(ARCHIVE_FILE, [])
            opens = [rec for rec in chain if rec.get("event") == "room.open"]
            assert len(opens) == 2
            assert {rec["ref"] for rec in opens} == {did_a, did_b}
            blob = json.dumps(chain, ensure_ascii=False)
            assert "margin note" not in blob and "private to B" not in blob
            assert _verify_chain(chain)
    finally:
        VAR, ROOMS_FILE, ARCHIVE_FILE = saved

    print("PASS: reading_rooms self-check (open, note, study, resume, "
          "idempotent reopen, per-did privacy, archive chain verified)")


if __name__ == "__main__":
    _self_check()
