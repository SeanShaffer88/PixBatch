"""Shared image loading and saving.

Handles the sharp edges once, for every op: EXIF orientation on load,
RGBA/palette flattening for JPEG, and explicit-format-over-extension.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

from .errors import PixBatchError

EXT_TO_FORMAT = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP",
    ".bmp": "BMP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}

FORMAT_TO_EXT = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "WEBP": ".webp",
    "BMP": ".bmp",
    "TIFF": ".tiff",
}

NAME_TO_FORMAT = {
    "png": "PNG",
    "jpeg": "JPEG",
    "jpg": "JPEG",
    "webp": "WEBP",
    "bmp": "BMP",
    "tiff": "TIFF",
}


def load_image(path: str | Path) -> Image.Image:
    """Open an image and apply its EXIF orientation."""
    p = Path(path)
    if not p.is_file():
        raise PixBatchError(f"input not found: {p}")
    try:
        img = Image.open(p)
        img.load()
    except Exception as exc:  # Pillow raises several error types here.
        raise PixBatchError(f"cannot read image {p}: {exc}") from exc
    return ImageOps.exif_transpose(img)


def file_format(path: str | Path) -> str | None:
    """Return the stored format name (PNG, JPEG, ...) without loading fully."""
    try:
        with Image.open(path) as img:
            return img.format
    except Exception as exc:
        raise PixBatchError(f"cannot read image {path}: {exc}") from exc


def resolve_format(output: str | Path, fmt: str | None) -> str:
    """Explicit --format wins; otherwise use the output extension."""
    if fmt:
        key = fmt.lower()
        if key not in NAME_TO_FORMAT:
            raise PixBatchError(f"unknown format: {fmt}")
        return NAME_TO_FORMAT[key]
    ext = Path(output).suffix.lower()
    if ext not in EXT_TO_FORMAT:
        raise PixBatchError(
            f"cannot tell the output format from the extension of {output}; "
            "pass --format"
        )
    return EXT_TO_FORMAT[ext]


def flatten_on_white(img: Image.Image) -> Image.Image:
    """Flatten alpha onto white and return an RGB image."""
    if img.mode in ("RGBA", "LA") or (
        img.mode == "P" and "transparency" in img.info
    ):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def check_separate_output(source: Path, output: Path) -> None:
    """Refuse an output that resolves to the input, including file aliases."""
    try:
        same = source.resolve() == output.resolve()
        if not same:
            try:
                same = source.samefile(output)
            except FileNotFoundError:
                pass
        if same:
            raise PixBatchError(f"output must differ from input: {output}")
        if output.is_symlink():
            raise PixBatchError(f"output must not be a symbolic link: {output}")
    except (OSError, RuntimeError) as exc:
        raise PixBatchError(f"cannot check output path {output}: {exc}") from exc


def save_image(
    img: Image.Image,
    output: str | Path,
    fmt: str | None = None,
    quality: int | None = None,
    *,
    source: str | Path,
) -> Path:
    """Save img to output, creating parent folders. Returns the path."""
    out = Path(output)
    pil_format = resolve_format(out, fmt)
    src = Path(source)
    check_separate_output(src, out)
    to_save = img
    if pil_format == "JPEG":
        to_save = flatten_on_white(img)
    elif pil_format == "BMP" and to_save.mode in ("RGBA", "LA", "P"):
        to_save = to_save.convert("RGB")
    params: dict = {}
    if quality is not None and pil_format in ("JPEG", "WEBP"):
        params["quality"] = quality
    temp_path = None
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=out.parent, prefix=".pixbatch-", suffix=".tmp",
            delete=False,
        ) as temp:
            temp_path = Path(temp.name)
            to_save.save(temp, format=pil_format, **params)
        check_separate_output(src, out)
        os.replace(temp_path, out)
    except PixBatchError:
        raise
    except Exception as exc:
        raise PixBatchError(f"cannot write image {out}: {exc}") from exc
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return out
