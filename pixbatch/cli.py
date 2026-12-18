"""Command line entry point. Parsing only; work lives in pixbatch.ops."""

from __future__ import annotations

import argparse
import sys

from .errors import PixBatchError
from .ops import batch as batch_op
from .ops import convert, crop, info, resize, thumb, watermark

IMAGE_OPS = {
    "resize": resize.run,
    "crop": crop.run,
    "convert": convert.run,
    "watermark": watermark.run,
    "thumb": thumb.run,
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pixbatch",
        description="Small, fast batch image engine: resize, crop, "
        "convert, watermark, thumbnails.",
    )
    p.add_argument("--quiet", action="store_true", help="less output")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("resize", help="resize an image")
    r.add_argument("input")
    r.add_argument("output")
    r.add_argument("--width", type=int)
    r.add_argument("--height", type=int)
    r.add_argument(
        "--fit", choices=["contain", "cover", "stretch"], default="contain"
    )
    r.add_argument(
        "--keep-aspect",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="keep the aspect ratio (default; --no-keep-aspect to stretch)",
    )
    r.add_argument("--quality", type=int)

    c = sub.add_parser("crop", help="crop an image")
    c.add_argument("input")
    c.add_argument("output")
    c.add_argument("--x", type=int)
    c.add_argument("--y", type=int)
    c.add_argument("--width", type=int, required=True)
    c.add_argument("--height", type=int, required=True)
    c.add_argument(
        "--gravity",
        choices=["center", "top", "bottom", "left", "right"],
        help="crop-to-size anchor when --x/--y are not given",
    )
    c.add_argument("--quality", type=int)

    v = sub.add_parser("convert", help="convert an image format")
    v.add_argument("input")
    v.add_argument("output")
    v.add_argument(
        "--format", choices=["png", "jpeg", "webp", "bmp", "tiff"]
    )
    v.add_argument("--quality", type=int)

    w = sub.add_parser("watermark", help="draw text on an image")
    w.add_argument("input")
    w.add_argument("output")
    w.add_argument("--text", required=True)
    w.add_argument(
        "--position",
        choices=["br", "bl", "tr", "tl", "center"],
        default="br",
    )
    w.add_argument("--opacity", type=int, default=128, help="0-255")
    w.add_argument("--size", type=int, default=24)
    w.add_argument("--quality", type=int)

    t = sub.add_parser("thumb", help="make a square thumbnail")
    t.add_argument("input")
    t.add_argument("output")
    t.add_argument("--size", type=int, default=256)
    t.add_argument("--quality", type=int)

    i = sub.add_parser("info", help="print image info as JSON")
    i.add_argument("input")

    b = sub.add_parser("batch", help="run a JSON job file")
    b.add_argument("job")
    return p


def _params_from_args(args: argparse.Namespace) -> dict:
    keys = (
        "width", "height", "fit", "keep_aspect", "x", "y", "gravity",
        "format", "quality", "text", "position", "opacity", "size",
    )
    return {k: getattr(args, k) for k in keys if hasattr(args, k)}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "batch":
            batch_op.run_batch(args.job, quiet=args.quiet)
        elif args.command == "info":
            info.run(args.input, None, {})
        else:
            IMAGE_OPS[args.command](
                args.input, args.output, _params_from_args(args)
            )
            if not args.quiet:
                print(f"{args.input} -> {args.output}")
    except PixBatchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
