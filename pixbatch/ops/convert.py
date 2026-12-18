"""Convert: re-encode an image in another format."""

from __future__ import annotations

from ..imaging import load_image, save_image


def run(input_path: str, output_path: str, params: dict) -> None:
    img = load_image(input_path)
    save_image(
        img, output_path, params.get("format"), params.get("quality"),
        source=input_path,
    )
