"""guilds/aeth/tool.py — the Illuminator's Workbench of the Guild of Arts & Vision.

illuminate_title(title, width=60) renders a deterministic ASCII
'illuminated manuscript' banner: a heavy bordered folio, an ornament row whose
motif is chosen by the title's own hash, a small 'illuminatio' caption flanked
by florets, the title centered with a rubricated initial capital ([T]he...),
and the ornament mirrored at the foot. Standard library only, no dependencies;
identical inputs always yield identical output, so banners can label knowledge
items (var/k_<id>.md) and diary pages (var/guild_aeth_diary.json) reproducibly
across the University.

Public API:
    illuminate_title(title: str, width: int = 60) -> str
    main(argv=None) -> int   (CLI: python tool.py "A Title" [--width 60];
                              with no title it prints a small demo)

Registered in the House canon by guilds/aeth/guild.py::seed_canon()
(entrypoint 'guilds/aeth/tool.py', var/skills.json).
"""

import argparse
import hashlib
import textwrap

_MOTIFS = ("~*~", ".o.", ":*:", "~+~", ".x.", "*.*", ":~:", "+.+")
_FLORETS = ("<*>", "(o)", "-+-", "<#>", "{*}", "~~~", "[+]", "=o=")
_MIN_WIDTH = 24


def _digest(title):
    return hashlib.sha256(title.strip().encode("utf-8")).digest()


def illuminate_title(title, width=60):
    """Return the title as a deterministic ASCII illuminated banner.

    Every line of the result is exactly `width` characters. Raises ValueError
    on an empty title or a width below 24 (too narrow to hold the caption)."""
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    clean = " ".join(title.split())
    if not clean:
        raise ValueError("title must not be empty")
    width = int(width)
    if width < _MIN_WIDTH:
        raise ValueError(f"width must be at least {_MIN_WIDTH} to hold an illumination")

    d = _digest(clean)
    motif = _MOTIFS[d[0] % len(_MOTIFS)]
    floret = _FLORETS[d[1] % len(_FLORETS)]
    inner = width - 2

    # the rubricated initial: the first letter set apart, as in a manuscript
    if clean[0].isalpha():
        display = "[" + clean[0] + "]" + clean[1:]
    else:
        display = clean

    wrap_width = inner - 4
    title_lines = textwrap.wrap(display, wrap_width) or [display]

    ornament = (motif * (inner // len(motif) + 1))[:inner]
    caption = f"{floret} illuminatio {floret}"

    rows = ["+" + "=" * inner + "+"]
    rows.append("|" + ornament + "|")
    rows.append("|" + caption.center(inner) + "|")
    rows.append("|" + " " * inner + "|")
    for line in title_lines:
        rows.append("|" + line.center(inner) + "|")
    rows.append("|" + " " * inner + "|")
    rows.append("|" + ornament + "|")
    rows.append("+" + "=" * inner + "+")
    return "\n".join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Render a deterministic ASCII illuminated banner for a title."
    )
    parser.add_argument("title", nargs="*", help="the title to illuminate")
    parser.add_argument("--width", "-w", type=int, default=60, help="banner width (default 60)")
    args = parser.parse_args(argv)
    if not args.title:
        # tiny demo: two banners straight from the workbench
        print(illuminate_title("The Boundless Art of EuEarth", args.width))
        print()
        print(illuminate_title("Notan and Tone", 44))
        return 0
    print(illuminate_title(" ".join(args.title), args.width))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
