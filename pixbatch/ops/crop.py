"""Crop: by box (--x/--y/--width/--height) or by size plus --gravity."""

from __future__ import annotations

from PIL import Image

from ..errors import PixBatchError
from ..imaging import load_image, save_image

GRAVITIES = ("center", "top", "bottom", "left", "right")


def _gravity_origin(
    img_w: int, img_h: int, width: int, height: int, gravity: str
) -> tuple[int, int]:
    cx = (img_w - width) // 2
    cy = (img_h - height) // 2
    if gravity == "center":
        return cx, cy
    if gravity == "top":
        return cx, 0
    if gravity == "bottom":
        return cx, img_h - height
    if gravity == "left":
        return 0, cy
    if gravity == "right":
        return img_w - width, cy
    raise PixBatchError(f"unknown gravity: {gravity}")


def do_crop(
    img: Image.Image,
    x: int | None,
    y: int | None,
    width: int | None,
    height: int | None,
    gravity: str | None = None,
) -> Image.Image:
    """Crop img. With x/y: box crop. Else: width/height plus gravity."""
    if width is None or height is None or width <= 0 or height <= 0:
        raise PixBatchError("crop needs positive --width and --height")
    img_w, img_h = img.size
    if x is not None or y is not None:
        if x is None or y is None:
            raise PixBatchError("crop box mode needs both --x and --y")
        if x < 0 or y < 0 or x + width > img_w or y + height > img_h:
            raise PixBatchError(
                f"crop box ({x}, {y}, {width}x{height}) is outside the "
                f"image ({img_w}x{img_h})"
            )
        return img.crop((x, y, x + width, y + height))
    if width > img_w or height > img_h:
        raise PixBatchError(
            f"crop size {width}x{height} is larger than the image "
            f"({img_w}x{img_h})"
        )
    ox, oy = _gravity_origin(img_w, img_h, width, height, gravity or "center")
    return img.crop((ox, oy, ox + width, oy + height))


def run(input_path: str, output_path: str, params: dict) -> None:
    img = load_image(input_path)
    out = do_crop(
        img,
        params.get("x"),
        params.get("y"),
        params.get("width"),
        params.get("height"),
        params.get("gravity"),
    )
    save_image(
        out, output_path, params.get("format"), params.get("quality"),
        source=input_path,
    )
