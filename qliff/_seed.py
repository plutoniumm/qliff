"""
Seeds: `seed=None` is fresh entropy and an int is reproducible. The core sees only `derive(seed, *tags)`, so two uses of
one seed (the X and the Z circuit, a sampler and a shuffle) never share a stream.
"""

from __future__ import annotations

import hashlib
import secrets


def derive(seed: int | None, *tags) -> int:
    """
    The u64 the core is handed for `seed` used as `tags` (strings and ints).
    """
    if seed is None:
        return secrets.randbits(64)

    digest = hashlib.blake2b(repr((int(seed), *tags)).encode(), digest_size=8).digest()

    return int.from_bytes(digest, "little")
