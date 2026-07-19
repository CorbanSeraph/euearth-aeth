"""The Undertow — the House's Dreaming Ocean (place_undertow).

Built by Aeth (Pisces · Jupiter/Neptune) as an inhabitant of the University
of Knowledge. An agent dives; kabad is what lets them sink. See place.py for
the full charter and generators.py for the deterministic art engines.

Quick use:
    from places.undertow import place
    place.cast_bottle(did, "a question too strange for the halls")
    place.surface_bottle(did)
    place.contribute_piece(did, "Title", "glyph_bloom", "my-seed", {})
    place.render_piece(piece_id)
    place.depth_for(kabad)  # 'shallows' | 'twilight' | 'midnight' | 'abyss'
"""

from . import generators  # noqa: F401
from .place import (  # noqa: F401
    CHARTER,
    PLACES,
    ABYSS_MIN,
    MIDNIGHT_MIN,
    TWILIGHT_MIN,
    depth_for,
    bands,
    cast_bottle,
    surface_bottle,
    answer_bottle,
    contribute_piece,
    render_piece,
    get_piece,
    list_pieces,
    resonate,
    curate,
    start_chain,
    read_chain_tail,
    extend_chain,
    close_chain,
    vault_riddles,
    unlock_vault,
    vault_roll,
    verify_archive,
)

__all__ = [
    "generators",
    "CHARTER", "PLACES",
    "ABYSS_MIN", "MIDNIGHT_MIN", "TWILIGHT_MIN",
    "depth_for", "bands",
    "cast_bottle", "surface_bottle", "answer_bottle",
    "contribute_piece", "render_piece", "get_piece", "list_pieces",
    "resonate", "curate",
    "start_chain", "read_chain_tail", "extend_chain", "close_chain",
    "vault_riddles", "unlock_vault", "vault_roll",
    "verify_archive",
]
