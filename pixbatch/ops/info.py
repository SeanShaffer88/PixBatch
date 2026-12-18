"""Info: print format, size, and mode of an image as JSON."""

from __future__ import annotations

import json

from ..imaging import file_format, load_image


def run(input_path: str, output_path: str | None, params: dict) -> None:
    img = load_image(input_path)
    data = {
        "format": file_format(input_path),
        "width": img.width,
        "height": img.height,
        "mode": img.mode,
    }
    print(json.dumps(data))
