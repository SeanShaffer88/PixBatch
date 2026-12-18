"""Thumb: square thumbnail by center cover-crop, then resize."""

from __future__ import annotations

from PIL import Image

from ..errors import PixBatchError
from ..imaging import load_image, save_image

LANCZOS = Image.Resampling.LANCZOS


def do_thumb(img: Image.Image, size: int) -> Image.Image:
    """Center-crop the largest square, then resize to size x size."""
    if size <= 0:
        raise PixBatchError("--size must be a positive number")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    square = img.crop((left, top, left + side, top + side))
    return square.resize((size, size), LANCZOS)


def run(input_path: str, output_path: str, params: dict) -> None:
    img = load_image(input_path)
    out = do_thumb(img, params.get("size", 256))
    save_image(
        out, output_path, params.get("format"), params.get("quality"),
        source=input_path,
    )
