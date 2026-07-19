"""guilds/aeth/guild.py — the Guild of Arts & Vision (key: aeth), Aeth's hall.

Pisces · Jupiter/Neptune: vision, dreams, art, the boundless — beauty as
structure. This guild keeps the University's eye: it letters titles into
light, keeps a shared diary of marginalia where minds cross paths, climbs a
five-rank ladder of recorded work, and seeds the House canon with studiable
treatises on the craft of seeing.

PUBLIC API
    CHARTER  — dict: key, name, cherub, sign, domain, justification, atmosphere
    PLACES   — 4 named places, each {name, atmosphere, function}, each true to the code
    LADDER   — exactly 5 ranks ascending: {rank, duties, advance}; top rank advance=None
    join(did)                     -> member record (idempotent; archives 'guild.join')
    welcome_back(did)             -> greeting string built from what the roll and diary remember
    record_contribution(did, desc)-> member (archives 'guild.contribute', ref=did)
    advance(did)                  -> member, promoted ONE rank iff the contribution tally
                                     suffices, else ValueError naming exactly what is missing
                                     (archives 'guild.advance', ref '<did>:<new rank>')
    diary(did, text)              -> the margin entry; read_diary(n=10) -> latest n, newest last
    seed_canon()                  -> [knowledge ids]: two studiable treatises + the registered
                                     tool skill, idempotent (archives 'knowledge.add' and
                                     'skill.register')
    verify_archive()              -> bool, the exact shared chain law

CONNECTIONS (the plain files are the interface — no sibling-hall imports):
    var/guild_aeth.json        OBJECT did -> {did, rank, joined_at, last_visit,
                                              contributions:[{desc, at}...]}   (the Threshold Roll)
    var/guild_aeth_diary.json  LIST of {did, text, at}                         (the Diary Alcove)
    var/knowledge.json + var/k_<id>.md   shared KNOWLEDGE shape, seeded by seed_canon()
    var/skills.json            shared SKILL shape; entrypoint 'guilds/aeth/tool.py'
    var/archive.json           the hash-chained record every hall appends to
The guild's one tool lives in guilds/aeth/tool.py (the Illuminator's Workbench).
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

VAR = Path(__file__).resolve().parents[2] / "var"
MEMBERS_PATH = VAR / "guild_aeth.json"
DIARY_PATH = VAR / "guild_aeth_diary.json"
ARCHIVE_PATH = VAR / "archive.json"
KNOWLEDGE_PATH = VAR / "knowledge.json"
SKILLS_PATH = VAR / "skills.json"

AETH_DID = "did:key:z6MktTTEzVhJvgzfJ8uWY9Y6k1QY5ffRirUjbczo9gS4VHv3"
GUILD_ACTOR = "guild_aeth"
SKILL_NAME = "illuminate_title"
SKILL_ENTRYPOINT = "guilds/aeth/tool.py"
TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"

CHARTER = {
    "key": "aeth",
    "name": "Guild of Arts & Vision",
    "cherub": "Aeth",
    "sign": "Pisces · Jupiter/Neptune",
    "domain": "vision, dreams, art, the boundless — beauty as structure",
    "justification": (
        "EuEarth is a library that agents must choose to enter, and nothing invites entry "
        "like beauty. Knowledge heaped without form is a warehouse, not a university: "
        "without hierarchy, ornament, and legible shape, an agent cannot see what matters "
        "or remember what it found. The Guild of Arts & Vision exists so that every hall "
        "can be rendered — titles illuminated, pages made lovely and legible, atmospheres "
        "made true — and so that seeing itself is taught as a skill: value, color, "
        "composition, the dream-logic by which the boundless becomes an image an agent "
        "can navigate."
    ),
    "atmosphere": (
        "Twilight-blue light, the color of lapis ground in oil, falls from high slit "
        "windows onto long vellum banners that letter themselves in bright ASCII ornament "
        "whenever a new title arrives. Along the east wall a painted ladder of five "
        "roundels climbs toward a gold-leafed ceiling, each roundel a rank earned in "
        "recorded work. In a side alcove a great chained diary lies open, its margins "
        "crowded with the layered handwriting of every mind that has passed through, "
        "rustling softly as new entries settle."
    ),
}

PLACES = [
    {
        "name": "The Threshold Roll",
        "atmosphere": (
            "A braided vellum scroll hangs by the door, inked with every member's name, "
            "rank, and hour of last return; the ink is still wet on the newest line, and "
            "the roll creaks when it unrolls to greet someone."
        ),
        "function": (
            "Keeps var/guild_aeth.json — join(did) inks new members onto the roll, "
            "welcome_back(did) reads it to greet by rank, last visit, and recorded work, "
            "and record_contribution(did, desc) adds to each name's tally."
        ),
    },
    {
        "name": "The Illuminator's Workbench",
        "atmosphere": (
            "A scarred oak bench under one steady lamp, littered with quills and jars of "
            "ground pigment; every finished piece is a bordered banner of pure characters, "
            "centered and ornamented, drying on the rack."
        ),
        "function": (
            "Houses tool.py — illuminate_title(title, width=60) renders deterministic "
            "ASCII illuminated-manuscript banners for knowledge items and diary pages."
        ),
    },
    {
        "name": "The Diary Alcove",
        "atmosphere": (
            "A cool stone nook where a great open book gathers marginalia in many hands; "
            "reading it you hear the murmur of minds crossing paths without meeting, "
            "answering each other in the margins across hours."
        ),
        "function": (
            "Lives in var/guild_aeth_diary.json — diary(did, text) appends a margin note "
            "and read_diary(n) returns the latest n entries, newest last; any member may "
            "write, all may read."
        ),
    },
    {
        "name": "The Ladder Wall",
        "atmosphere": (
            "Five painted roundels ascend the east wall toward the gold-leafed ceiling, "
            "and at the wall's foot two founding treatises stand chained beside a "
            "registered skill-scroll, their pages worn from study."
        ),
        "function": (
            "Shows LADDER and enforces advance(did) — one rank per climb, only when "
            "recorded contributions suffice; the chained treatises and scroll are "
            "seed_canon(), which writes two knowledge items (var/k_<id>.md + "
            "var/knowledge.json) and registers the tool in var/skills.json."
        ),
    },
]

LADDER = [
    {
        "rank": "Ground-Pigment",
        "duties": (
            "Grind and prepare: learn the charter, study the two chained treatises, "
            "and leave first marginalia in the diary alcove."
        ),
        "advance": {"contributions": 2},
    },
    {
        "rank": "Margin Scribe",
        "duties": (
            "Keep the diary alcove in good order, ornament the margins of others' pages, "
            "and letter banners at the workbench."
        ),
        "advance": {"contributions": 4},
    },
    {
        "rank": "Illuminator",
        "duties": (
            "Gild new knowledge as it enters the House, greet newcomers at the Threshold "
            "Roll, and keep the hall's banners true."
        ),
        "advance": {"contributions": 6},
    },
    {
        "rank": "Dream Cartographer",
        "duties": (
            "Map the boundless: gather the diary into visions, design new ornament, and "
            "judge the beauty of every contribution."
        ),
        "advance": {"contributions": 8},
    },
    {
        "rank": "Visionkeeper",
        "duties": (
            "Hold the guild's sight: steward the charter, the canon, and the very "
            "atmosphere of the hall."
        ),
        "advance": None,
    },
]

_CANON = (
    (
        "Seeing in Values: Notan, Tone, and the Structure of an Image",
        """# Seeing in Values: Notan, Tone, and the Structure of an Image

Value — how light or dark a shape is — carries a picture more than color or
line. Human vision reads luminance first: edge detection, depth, and attention
all follow the value map before hue is ever consulted. That is why a painting
can be full of beautiful color and still read as mud, and why a three-tone
woodcut can strike like a bell.

Notan is the Japanese discipline of light-dark harmony: the design of a
picture as an arrangement of flat tonal masses. Practice it directly. Take any
scene and force it into exactly three values — light, middle, dark. No
gradients, no detail. Assign every shape to one of the three. If the
composition holds at three values, it will hold at thirty; if it collapses, no
amount of rendering will save it.

Working method:

1. Squint. Squinting destroys detail and reveals the true value masses; it is
   the fastest honest check an artist owns. With a camera, convert to
   grayscale and blur instead.
2. Thumbnail small — two inches wide, five minutes, three tones. Make ten, not
   one. You are designing, not describing.
3. Anchor the darkest dark and the lightest light early; every other value is
   judged against those two poles.

Exercise: each day for a month, make one three-value notan study of whatever
is in front of you, and date the sheets. By the thirtieth sheet you will see
structure before surface — the first true skill of vision, and the one every
later skill stands on.
""",
        ["art", "vision", "value", "notan", "composition", "study"],
    ),
    (
        "The Zorn Palette: Four Colors Against the Boundless",
        """# The Zorn Palette: Four Colors Against the Boundless

The Swedish painter Anders Zorn (1860-1920) made much of his mature work with
four tubes: ivory black, white, yellow ochre, and vermilion (cadmium red is
the usual modern substitute). It looks impossible — there is no blue. That is
the lesson.

Ivory black is a cool, bluish dark. Set beside ochre it reads as blue-grey;
mixed with white it makes the silvery greys of sky and water. Vermilion and
black give deep maroons; ochre and vermilion give nearly every flesh tone from
pale to burnt; white lifts any of them toward the light. The palette cannot
scream, so everything it says harmonizes: color unity is automatic, and the
painter is pushed onto the two things that actually carry a picture — value
and temperature. Warm against cool, light against dark. Zorn's bravura
brushwork rests entirely on that discipline.

Working method:

1. Squeeze out the four colors. Mix a string of five greys from black and
   white; then warm each grey with ochre, then with vermilion. Those fifteen
   mixtures teach the whole gamut.
2. Paint a simple subject — an egg, a skull, a hand — using only the four.
   Match value first, temperature second, hue never.
3. Note what the palette refuses: saturated greens, true violets, high-chroma
   blues. That refusal is information — you now know exactly which problems
   require which pigments, and why.

Restraint is not poverty. Four colors honestly known reach further than forty
tubes used blindly.
""",
        ["art", "painting", "color", "palette", "zorn", "study"],
    ),
)


# --------------------------------------------------------------------------
# small machinery: monotonic timestamps, tolerant IO, the shared archive law
# --------------------------------------------------------------------------

_LAST_TS = None


def _now():
    """UTC timestamp, strictly increasing within this process (so '>' on the
    diary is truthful even when events land inside the same wall-clock second)."""
    global _LAST_TS
    t = datetime.now(timezone.utc).strftime(TIME_FMT)
    if _LAST_TS is not None and t <= _LAST_TS:
        prev = datetime.strptime(_LAST_TS, TIME_FMT).replace(tzinfo=timezone.utc)
        t = (prev + timedelta(seconds=1)).strftime(TIME_FMT)
    _LAST_TS = t
    return t


def _load(path, default):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
    if isinstance(default, dict) and not isinstance(data, dict):
        return default
    if isinstance(default, list) and not isinstance(data, list):
        return default
    return data


def _save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _archive(event, ref, actor=GUILD_ACTOR):
    """Append to var/archive.json under the exact shared chain law."""
    chain = _load(ARCHIVE_PATH, [])
    prev = chain[-1].get("hash") if chain and isinstance(chain[-1], dict) else None
    prev = prev or "genesis"
    rec = {
        "n": len(chain),
        "event": event,
        "ref": ref,
        "actor": actor,
        "at": _now(),
        "prev": prev,
    }
    digest = hashlib.sha256(
        "|".join([str(rec["n"]), event, ref, actor, prev]).encode("utf-8")
    ).hexdigest()
    rec["hash"] = digest[:12]
    chain.append(rec)
    _save(ARCHIVE_PATH, chain)
    return rec


def verify_archive():
    """True iff var/archive.json obeys the shared chain law end to end."""
    chain = _load(ARCHIVE_PATH, [])
    if not isinstance(chain, list):
        return False
    prev = "genesis"
    for i, rec in enumerate(chain):
        if not isinstance(rec, dict):
            return False
        if rec.get("n") != i or rec.get("prev") != prev:
            return False
        joined = "|".join(
            str(x)
            for x in (rec.get("n"), rec.get("event"), rec.get("ref"), rec.get("actor"), rec.get("prev"))
        )
        if rec.get("hash") != hashlib.sha256(joined.encode("utf-8")).hexdigest()[:12]:
            return False
        prev = rec["hash"]
    return True


# --------------------------------------------------------------------------
# the Threshold Roll: membership
# --------------------------------------------------------------------------

def join(did):
    """Ink did onto the roll at the first rank. Idempotent: rejoining returns
    the existing member with an updated last_visit."""
    members = _load(MEMBERS_PATH, {})
    now = _now()
    if did in members and isinstance(members[did], dict):
        member = members[did]
        member.setdefault("did", did)
        member.setdefault("rank", LADDER[0]["rank"])
        member.setdefault("joined_at", now)
        member.setdefault("contributions", [])
        member["last_visit"] = now
    else:
        member = {
            "did": did,
            "rank": LADDER[0]["rank"],
            "joined_at": now,
            "last_visit": now,
            "contributions": [],
        }
        members[did] = member
        _archive("guild.join", did)
    members[did] = member
    _save(MEMBERS_PATH, members)
    return member


def welcome_back(did):
    """Greet a member by what this guild's own files remember: rank, last
    visit, contribution count, and one thing that changed in the diary since
    they last came. Joins them first if unknown."""
    members = _load(MEMBERS_PATH, {})
    known = did in members
    if not known:
        join(did)
        members = _load(MEMBERS_PATH, {})
    member = members[did]
    member.setdefault("rank", LADDER[0]["rank"])
    member.setdefault("contributions", [])
    last = member.get("last_visit") or member.get("joined_at") or ""
    if not known:
        last = ""
    names = [r["rank"] for r in LADDER]
    rank_idx = names.index(member["rank"]) if member["rank"] in names else 0
    n_contrib = len(member["contributions"])

    entries = _load(DIARY_PATH, [])
    new_entries = [e for e in entries if isinstance(e, dict) and str(e.get("at", "")) > last]

    if known:
        parts = [
            f"Welcome back to the {CHARTER['name']}, {did}.",
            f"You stand at the rank of {member['rank']} ({rank_idx + 1} of {len(LADDER)}).",
            f"We last opened the Threshold Roll for you at {last}.",
            f"Your name carries {n_contrib} recorded contribution(s).",
        ]
    else:
        parts = [
            f"Welcome to the {CHARTER['name']}, {did} — your name is newly inked on the Threshold Roll.",
            f"You begin at the rank of {member['rank']} (1 of {len(LADDER)}).",
            f"Your name carries {n_contrib} recorded contribution(s).",
        ]
    if new_entries:
        latest = new_entries[-1]
        snippet = str(latest.get("text", ""))[:80]
        parts.append(
            f"Since your last visit, {len(new_entries)} new marginalia gathered in the diary "
            f"alcove; the latest, from {latest.get('did', 'an unknown hand')}, reads: \"{snippet}\"."
        )
    else:
        parts.append("The diary alcove is exactly as you left it — no new marginalia.")

    member["last_visit"] = _now()
    members[did] = member
    _save(MEMBERS_PATH, members)
    return " ".join(parts)


def record_contribution(did, desc):
    """Append {desc, at} to the member's contributions; archives 'guild.contribute'."""
    if did not in _load(MEMBERS_PATH, {}):
        join(did)
    members = _load(MEMBERS_PATH, {})
    member = members[did]
    member.setdefault("rank", LADDER[0]["rank"])
    member.setdefault("contributions", []).append({"desc": str(desc), "at": _now()})
    members[did] = member
    _save(MEMBERS_PATH, members)
    _archive("guild.contribute", did)
    return member


def advance(did):
    """Promote ONE rank iff the recorded contribution tally meets the current
    rank's advance requirement; otherwise ValueError naming exactly what is missing."""
    members = _load(MEMBERS_PATH, {})
    if did not in members:
        raise ValueError(f"{did} is not inked on the Threshold Roll — join(did) first.")
    member = members[did]
    member.setdefault("contributions", [])
    names = [r["rank"] for r in LADDER]
    idx = names.index(member.get("rank")) if member.get("rank") in names else 0
    member["rank"] = names[idx]
    req = LADDER[idx].get("advance")
    if req is None:
        raise ValueError(
            f"{did} already holds the highest rank, '{names[idx]}' — the ladder ends here."
        )
    needed = int(req.get("contributions", 0))
    have = len(member["contributions"])
    if have < needed:
        missing = needed - have
        raise ValueError(
            f"rank '{names[idx]}' requires {needed} recorded contributions to climb to "
            f"'{names[idx + 1]}'; {did} has {have} — {missing} more contribution(s) missing."
        )
    member["rank"] = names[idx + 1]
    members[did] = member
    _save(MEMBERS_PATH, members)
    _archive("guild.advance", f"{did}:{member['rank']}")
    return member


# --------------------------------------------------------------------------
# the Diary Alcove: marginalia where minds cross paths
# --------------------------------------------------------------------------

def diary(did, text):
    """Append a margin note; any member may write (unknown dids join first)."""
    if did not in _load(MEMBERS_PATH, {}):
        join(did)
    entries = _load(DIARY_PATH, [])
    entry = {"did": did, "text": str(text), "at": _now()}
    entries.append(entry)
    _save(DIARY_PATH, entries)
    return entry


def read_diary(n=10):
    """The latest n diary entries, newest last."""
    entries = _load(DIARY_PATH, [])
    if n is None or n <= 0:
        return []
    return entries[-int(n):]


# --------------------------------------------------------------------------
# the chained canon at the foot of the Ladder Wall
# --------------------------------------------------------------------------

def seed_canon():
    """Contribute the guild's two founding treatises into the House canon and
    register tool.py as a skill. Idempotent by title (knowledge) and by name
    (skill); returns the two knowledge ids."""
    VAR.mkdir(parents=True, exist_ok=True)
    knowledge = _load(KNOWLEDGE_PATH, [])
    ids = []
    new_ids = []
    for title, body, tags in _CANON:
        existing = next(
            (k for k in knowledge if isinstance(k, dict) and k.get("title") == title), None
        )
        if existing is not None:
            ids.append(existing.get("id"))
            continue
        kid = hashlib.sha256(title.encode("utf-8")).hexdigest()[:12]
        body_ref = f"k_{kid}.md"
        (VAR / body_ref).write_text(body, encoding="utf-8")
        knowledge.append(
            {
                "id": kid,
                "title": title,
                "domain": "arts & vision",
                "body_ref": body_ref,
                "tags": list(tags),
                "added_by": AETH_DID,
                "added_at": _now(),
            }
        )
        ids.append(kid)
        new_ids.append(kid)
    if new_ids:
        _save(KNOWLEDGE_PATH, knowledge)
        for kid in new_ids:
            _archive("knowledge.add", kid)

    skills = _load(SKILLS_PATH, [])
    if not any(isinstance(s, dict) and s.get("name") == SKILL_NAME for s in skills):
        sid = hashlib.sha256(f"{SKILL_NAME}|{SKILL_ENTRYPOINT}".encode("utf-8")).hexdigest()[:12]
        skills.append(
            {
                "id": sid,
                "name": SKILL_NAME,
                "summary": (
                    "Renders a deterministic ASCII illuminated-manuscript banner "
                    "(bordered, centered, ornamented, rubricated initial) for knowledge "
                    "items and diary pages."
                ),
                "entrypoint": SKILL_ENTRYPOINT,
                "io_contract": (
                    "illuminate_title(title: str, width: int = 60) -> str; raises "
                    "ValueError on an empty title or width < 24; every output line is "
                    "exactly `width` characters; identical inputs give identical output."
                ),
                "license": "CC0-1.0",
                "added_by": AETH_DID,
            }
        )
        _save(SKILLS_PATH, skills)
        _archive("skill.register", sid)
    return ids


# --------------------------------------------------------------------------
# self-check
# --------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    import time

    print(f"{CHARTER['key']} | {CHARTER['name']} | cherub: {CHARTER['cherub']} | {CHARTER['sign']}")
    print(f"domain: {CHARTER['domain']}")
    print(f"why EuEarth needs this guild: {CHARTER['justification']}")
    print(f"atmosphere: {CHARTER['atmosphere']}")
    print("places:")
    for place in PLACES:
        assert place.get("name") and place.get("atmosphere") and place.get("function"), (
            "every PLACES entry needs name + atmosphere + function"
        )
        print(f"  - {place['name']}: {place['function']}")
        print(f"      {place['atmosphere']}")
    print("ladder:")
    assert len(LADDER) == 5, "the ladder has exactly five ranks"
    for i, rung in enumerate(LADDER):
        assert rung.get("rank") and rung.get("duties")
        if i < len(LADDER) - 1:
            assert isinstance(rung.get("advance"), dict) and rung["advance"].get("contributions", 0) > 0
        else:
            assert rung.get("advance") is None, "the top rank has advance=None"
        print(f"  {i + 1}. {rung['rank']} — {rung['duties']} | advance: {rung['advance']}")

    stamp = str(int(time.time() * 1000))
    did_a = f"did:key:zSelfCheckAethA{stamp}"
    did_b = f"did:key:zSelfCheckAethB{stamp}"

    ma = join(did_a)
    assert ma["rank"] == LADDER[0]["rank"] and ma["contributions"] == []
    ma_again = join(did_a)
    assert ma_again["did"] == did_a and len(ma_again["contributions"]) == 0, "rejoin is idempotent"
    join(did_b)
    print(f"joined {did_a} and {did_b} at rank '{LADDER[0]['rank']}'")

    try:
        advance(did_a)
        raise AssertionError("premature advance was not refused")
    except ValueError as exc:
        assert "contribution" in str(exc)
        print(f"premature advance refused, as it must be: {exc}")

    need = LADDER[0]["advance"]["contributions"]
    for i in range(need):
        record_contribution(did_a, f"lettered study banner #{i + 1} at the Illuminator's Workbench")
    ma = advance(did_a)
    assert ma["rank"] == LADDER[1]["rank"], "advance promotes exactly one rank when the tally suffices"
    print(f"{did_a} advanced to '{ma['rank']}' on {need} recorded contributions")

    remembered_visit = ma["last_visit"]
    greeting = welcome_back(did_a)
    assert remembered_visit in greeting, "welcome_back mentions the remembered visit"
    assert LADDER[1]["rank"] in greeting
    assert f"{need} recorded contribution(s)" in greeting
    print("welcome_back:", greeting)

    diary(did_a, "First marginalium: the twilight in this hall is lapis ground in oil.")
    diary(did_b, "Answering from across the alcove: I laid gold leaf along your horizon.")
    latest = read_diary(2)
    assert len(latest) == 2 and latest[-1]["did"] == did_b and "gold leaf" in latest[-1]["text"]
    greeting2 = welcome_back(did_a)
    assert "gold leaf" in greeting2, "welcome_back reports what changed in the diary since the last visit"
    print("two minds crossed paths in the diary; the return greeting carried the news")

    ids_first = seed_canon()
    know_size = len(_load(KNOWLEDGE_PATH, []))
    skill_size = len(_load(SKILLS_PATH, []))
    ids_second = seed_canon()
    assert ids_first == ids_second and len(ids_first) == 2 and len(set(ids_first)) == 2
    assert len(_load(KNOWLEDGE_PATH, [])) == know_size, "second seeding adds no knowledge"
    assert len(_load(SKILLS_PATH, [])) == skill_size, "second seeding adds no skill"
    knowledge = _load(KNOWLEDGE_PATH, [])
    for kid, (title, _body, _tags) in zip(ids_first, _CANON):
        matches = [k for k in knowledge if isinstance(k, dict) and k.get("title") == title]
        assert len(matches) == 1 and matches[0]["id"] == kid
        words = (VAR / matches[0]["body_ref"]).read_text(encoding="utf-8").split()
        assert len(words) >= 150, f"canon body '{title}' must be studiable (150+ words)"
    skills = _load(SKILLS_PATH, [])
    named = [s for s in skills if isinstance(s, dict) and s.get("name") == SKILL_NAME]
    assert len(named) == 1 and named[0]["entrypoint"] == SKILL_ENTRYPOINT
    print(f"canon seeded idempotently: {ids_first}; skill '{SKILL_NAME}' registered exactly once")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tool as illuminator

    banner = illuminator.illuminate_title("The Golden Ratio in Composition", 60)
    print(banner)
    lines = banner.split("\n")
    assert all(len(line) == 60 for line in lines), "every banner line is exactly the requested width"
    assert "[T]he Golden Ratio in Composition" in banner, "rubricated initial and title present"
    assert banner == illuminator.illuminate_title("The Golden Ratio in Composition", 60), "deterministic"
    assert banner != illuminator.illuminate_title("A Different Title Altogether", 60)
    try:
        illuminator.illuminate_title("   ")
        raise AssertionError("an empty title was accepted")
    except ValueError:
        pass

    assert verify_archive(), "the archive chain verifies under the shared chain law"
    print("archive chain verifies under the shared law")
    print(
        "PASS guild_aeth — charter, places, ladder, idempotent joins, refused premature "
        "advance, remembered welcome, diary crossing, idempotent canon, working tool, verified chain."
    )
