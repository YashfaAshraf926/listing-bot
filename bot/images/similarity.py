"""Perceptual difference hash (dHash) for comparing images.

Used to prove listing images have different compositions (not near-copies
of one layout) and that video frames show the intended images.
"""
from __future__ import annotations

from PIL import Image

HASH_SIZE = 16               # 16x16 = 256-bit hash


def dhash(image: Image.Image, size: int = HASH_SIZE) -> int:
    """Hash of horizontal brightness gradients on a tiny greyscale version."""
    small = image.convert("L").resize((size + 1, size), Image.LANCZOS)
    pixels = small.load()
    bits = 0
    for y in range(size):
        for x in range(size):
            bits = (bits << 1) | (pixels[x, y] > pixels[x + 1, y])
    return bits


def distance(hash_a: int, hash_b: int) -> int:
    """Number of differing bits (0 = identical composition)."""
    return bin(hash_a ^ hash_b).count("1")
