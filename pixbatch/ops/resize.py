"""Resize: fit a box by contain, cover, or stretch."""

from __future__ import annotations

from PIL import Image

from ..errors import PixBatchError
from ..imaging import load_image, save_image

LANCZOS = Image.Resampling.LANCZOS


def do_resize(
    img: Image.Image,
    width: int | None,
    height: int | None,
    fit: str = "contain",
    keep_aspect: bool = True,
) -> Image.Image:
    """Return img resized per the given box, fit, and aspect rule."""
    w, h = img.size
    if width is None and height is None:
        raise PixBatchError("resize needs --width, --height, or both")
    if width is not None and width <= 0:
        raise PixBatchError("--width must be a positive number")
    if height is not None and height <= 0:
        raise PixBatchError("--height must be a positive number")

    # One dimension only: scale proportionally.
    if width is None or height is None:
        if width is not None:
            new = (width, max(1, round(h * width / w)))
        else:
            new = (max(1, round(w * height / h)), height)
        return img.resize(new, LANCZOS)

    if fit == "stretch" or not keep_aspect:
        return img.resize((width, height), LANCZOS)

    if fit == "contain":
        out = img.copy()
        out.thumbnail((width, height), LANCZOS)
        return out

    if fit == "cover":
        scale = max(width / w, height / h)
        resized = img.resize(
            (max(1, round(w * scale)), max(1, round(h * scale))), LANCZOS
        )
        left = (resized.width - width) // 2
        top = (resized.height - height) // 2
        return resized.crop((left, top, left + width, top + height))

    raise PixBatchError(f"unknown fit: {fit}")


def run(input_path: str, output_path: str, params: dict) -> None:
    img = load_image(input_path)
    out = do_resize(
        img,
        params.get("width"),
        params.get("height"),
        params.get("fit", "contain"),
        params.get("keep_aspect", True),
    )
    save_image(
        out, output_path, params.get("format"), params.get("quality"),
        source=input_path,
    )
