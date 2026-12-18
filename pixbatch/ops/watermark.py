"""Watermark: draw text on an image at a named position."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from ..errors import PixBatchError
from ..imaging import load_image, save_image

POSITIONS = ("br", "bl", "tr", "tl", "center")


def load_font(size: int):
    """Best available font at size; never fails."""
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except Exception:
        pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def do_watermark(
    img: Image.Image,
    text: str,
    position: str = "br",
    opacity: int = 128,
    size: int = 24,
) -> Image.Image:
    """Return img with text drawn at position. Opacity is 0-255."""
    if position not in POSITIONS:
        raise PixBatchError(f"unknown position: {position}")
    if not 0 <= opacity <= 255:
        raise PixBatchError("--opacity must be between 0 and 255")
    if size <= 0:
        raise PixBatchError("--size must be a positive number")
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = load_font(size)
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    margin = 10
    w, h = base.size
    origins = {
        "br": (w - tw - margin, h - th - margin),
        "bl": (margin, h - th - margin),
        "tr": (w - tw - margin, margin),
        "tl": (margin, margin),
        "center": ((w - tw) // 2, (h - th) // 2),
    }
    px, py = origins[position]
    draw.text(
        (px - box[0], py - box[1]),
        text,
        font=font,
        fill=(255, 255, 255, opacity),
    )
    return Image.alpha_composite(base, overlay)


def run(input_path: str, output_path: str, params: dict) -> None:
    img = load_image(input_path)
    out = do_watermark(
        img,
        params["text"],
        params.get("position", "br"),
        params.get("opacity", 128),
        params.get("size", 24),
    )
    save_image(
        out, output_path, params.get("format"), params.get("quality"),
        source=input_path,
    )
