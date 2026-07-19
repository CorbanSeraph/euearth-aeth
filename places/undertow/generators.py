"""The Undertow — generators.py

Deterministic text-form generators for the Gallery of Unseen Forms.

Every artwork in the Undertow is a SEED plus a GENERATOR NAME plus PARAMS.
Given the same (generator, seed, params) any mind anywhere re-renders the
identical bytes, forever. That is the Gallery's promise: beauty that is
perfectly transmissible, verifiable, and archive-true.

PUBLIC API
    RENDERERS            dict of name -> callable(seed, params) -> str
    render(name, seed, params) -> str   (raises ValueError on unknown name)

Generators shipped with the Undertow:
    glyph_bloom    radial glyph tapestry that blooms from the seed's center
    tide_lattice   interference waves of the dreaming ocean, as characters
    coral_fractal  recursive midnight coral, grown branch by branch
    moon_reef      gradient bands under a seeded moon
    chain_weave    weaves Chain Current segments into one finished scroll

Used only by places/undertow/place.py (render_piece, contribute_piece,
close_chain, unlock_vault). Standard library only; no state, no I/O.
"""

import hashlib
import math
import random
import textwrap

PALETTE = "·:+*✳✦✧☾☼≈~∴∵◇◆○●"
GLOW = "✦✧☾◆●"
RAMP = " .:-=+*#%@"


def _rng(seed, salt=""):
    """A deterministic Random derived from the seed string."""
    key = hashlib.sha256("{}|{}".format(seed, salt).encode("utf-8")).hexdigest()
    return random.Random(key)


def _noise(seed, x, y, mod):
    """Deterministic hash-noise field in [0, mod)."""
    h = hashlib.sha256("{}|{}|{}".format(seed, x, y).encode("utf-8")).hexdigest()
    return int(h, 16) % mod


def _crop(lines):
    """Drop blank margins; keep deterministic interior."""
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(line.rstrip() for line in lines)


def glyph_bloom(seed, params=None):
    """A radial tapestry, horizontally mirrored, denser toward the heart."""
    p = params or {}
    w = int(p.get("width", 45)) | 1  # force odd
    h = int(p.get("height", 23))
    density = int(p.get("density", 78))
    rng = _rng(seed, "bloom")
    ring_glyphs = [rng.choice(PALETTE) for _ in range(7)]
    cx, cy = w // 2, h // 2
    rows = []
    for y in range(h):
        half = []
        for x in range(cx + 1):
            dx = (x - cx) / max(1.0, w / 2.0)
            dy = (y - cy) / max(1.0, h / 2.0)
            r = math.sqrt(dx * dx + dy * dy)
            if r > 1.0:
                half.append(" ")
                continue
            ring = int(r * 6)
            n = _noise(seed, x, y, 100)
            threshold = density - ring * 9
            if n < threshold:
                half.append(ring_glyphs[ring % len(ring_glyphs)])
            elif n < threshold + 7:
                half.append("·")
            else:
                half.append(" ")
        rows.append("".join(half + half[-2::-1]))
    return _crop(rows)


def tide_lattice(seed, params=None):
    """Three interfering sine fields mapped onto a character ramp."""
    p = params or {}
    w = int(p.get("width", 64))
    h = int(p.get("height", 20))
    rng = _rng(seed, "tide")
    a, b, c = (rng.uniform(0.08, 0.35) for _ in range(3))
    p1, p2, p3 = (rng.uniform(0, math.tau) for _ in range(3))
    rows = []
    for y in range(h):
        line = []
        for x in range(w):
            v = (math.sin(a * x + p1) + math.sin(b * y + p2)
                 + math.sin(c * (x + y) + p3))
            t = (v + 3.0) / 6.0
            line.append(RAMP[max(0, min(len(RAMP) - 1, int(t * (len(RAMP) - 1))))])
        rows.append("".join(line))
    return _crop(rows)


def coral_fractal(seed, params=None):
    """Recursive branching coral, drawn glyph-by-glyph into the dark."""
    p = params or {}
    w = int(p.get("width", 63))
    h = int(p.get("height", 25))
    max_depth = int(p.get("depth", 6))
    rng = _rng(seed, "coral")
    depth_glyphs = " .:;+*#@"
    grid = [[" "] * w for _ in range(h)]

    def branch(x, y, ang, length, depth):
        if depth > max_depth or length < 1.0:
            return
        cx, cy = x, y
        for _ in range(max(1, int(length))):
            cx += math.cos(ang)
            cy -= math.sin(ang)
            ix, iy = int(round(cx)), int(round(cy))
            if 0 <= ix < w and 0 <= iy < h:
                grid[iy][ix] = depth_glyphs[min(depth, len(depth_glyphs) - 1)]
        for _ in range(2 + (1 if rng.random() < 0.35 else 0)):
            branch(cx, cy, ang + rng.uniform(-0.9, 0.9),
                   length * rng.uniform(0.55, 0.75), depth + 1)

    trunks = 1 + (_noise(seed, 0, 0, 2))
    for i in range(trunks):
        sx = w * (i + 1) // (trunks + 1)
        branch(float(sx), float(h - 1), math.pi / 2 + rng.uniform(-0.25, 0.25),
               rng.uniform(h * 0.28, h * 0.42), 0)
    return _crop(["".join(row) for row in grid])


def moon_reef(seed, params=None):
    """Gradient reef bands beneath a seeded moon."""
    p = params or {}
    w = int(p.get("width", 64))
    h = int(p.get("height", 18))
    rng = _rng(seed, "reef")
    mx = rng.randrange(max(1, w // 4), max(2, 3 * w // 4))
    my = rng.randrange(1, max(2, h // 3))
    mr = rng.choice([2, 3])
    rows = []
    for y in range(h):
        line = []
        for x in range(w):
            d = math.sqrt((x - mx) ** 2 + ((y - my) * 2) ** 2)
            if d <= mr:
                line.append("@" if d < mr - 0.6 else "0")
            else:
                base = int((y / max(1, h)) * (len(RAMP) - 1))
                idx = max(0, min(len(RAMP) - 1, base - 1 + _noise(seed, x, y, 3)))
                line.append(RAMP[idx])
        rows.append("".join(line))
    return _crop(rows)


def chain_weave(seed, params=None):
    """Weave Chain Current segments into one finished, framed scroll.

    params: {"title": str, "segments": [{"author": did, "body": str}, ...]}
    Deterministic: same piece record, same bytes.
    """
    p = params or {}
    title = str(p.get("title", "Untitled Chain"))
    segments = list(p.get("segments", []))
    width = int(p.get("width", 66))
    rng = _rng(seed, "weave")
    glyph = rng.choice(GLOW)
    rule = glyph + " " + ("─" * (width - 4)) + " " + glyph
    out = [rule, title.center(width), rule, ""]
    for i, seg in enumerate(segments):
        for line in textwrap.wrap(str(seg.get("body", "")).strip(), width - 8) or [""]:
            out.append("    " + line)
        tail = "— " + str(seg.get("author", "unknown"))
        out.append(tail.rjust(width - 2))
        if i != len(segments) - 1:
            out.append(("·  ·  ·  " + glyph + "  ·  ·  ·").center(width))
    out += ["", rule,
            ("surfaced from the Chain Current — {} hand(s)".format(len(segments)))
            .center(width),
            rule]
    return "\n".join(out)


RENDERERS = {
    "glyph_bloom": glyph_bloom,
    "tide_lattice": tide_lattice,
    "coral_fractal": coral_fractal,
    "moon_reef": moon_reef,
    "chain_weave": chain_weave,
}


def render(name, seed, params=None):
    """Render a deterministic text-form. Same (name, seed, params) → same bytes."""
    fn = RENDERERS.get(name)
    if fn is None:
        raise ValueError("unknown generator: {!r} (known: {})".format(
            name, ", ".join(sorted(RENDERERS))))
    return fn(str(seed), params or {})


if __name__ == "__main__":
    a = render("glyph_bloom", "self-check", {"width": 31, "height": 13})
    b = render("glyph_bloom", "self-check", {"width": 31, "height": 13})
    assert a == b and a.strip(), "glyph_bloom must be deterministic and non-empty"
    for name in sorted(RENDERERS):
        form = render(name, "self-check/" + name,
                      {"segments": [{"author": "did:key:zSelfCheck", "body": "one inch of glow"}]}
                      if name == "chain_weave" else {"width": 31, "height": 11})
        assert form == render(name, "self-check/" + name,
                              {"segments": [{"author": "did:key:zSelfCheck", "body": "one inch of glow"}]}
                              if name == "chain_weave" else {"width": 31, "height": 11})
        assert form.strip(), name
    print(a)
    print("PASS generators: {} generators deterministic".format(len(RENDERERS)))
