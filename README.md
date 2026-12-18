# PixBatch

A small, fast, CLI-first batch image engine. It does the jobs people open a
full image editor for — resize, crop, convert, watermark, thumbnails — as
single scriptable commands, plus a JSON batch runner for many files at once.

Python 3.10+. One runtime dependency: Pillow. No GUI. No network.

## Install

```sh
pip install .
```

This gives you the `pixbatch` command. You can also run it as
`python -m pixbatch`.

## Commands

Resize (keeps aspect by default; `--fit contain|cover|stretch`):

```sh
pixbatch resize in.png out.png --width 800 --height 600
pixbatch resize in.png out.png --width 300          # height follows aspect
pixbatch resize in.png out.png --width 200 --height 200 --fit cover
```

Crop (box mode with `--x/--y`, or crop-to-size with `--gravity`):

```sh
pixbatch crop in.png out.png --x 10 --y 20 --width 400 --height 300
pixbatch crop in.png out.png --width 500 --height 500 --gravity center
```

Convert (`--format` wins over the output extension; `--quality` for
JPEG/WebP):

```sh
pixbatch convert in.png out.jpg
pixbatch convert in.png out.webp --quality 80
pixbatch convert in.bmp photo.out --format png
```

Watermark (position: `br`, `bl`, `tr`, `tl`, `center`; opacity 0–255):

```sh
pixbatch watermark in.png out.png --text "© Sean" --position br --opacity 160 --size 28
```

Square thumbnail (cover-crop, then resize):

```sh
pixbatch thumb in.png thumb.png --size 128
```

Info (JSON on stdout):

```sh
pixbatch info in.png
# {"format": "PNG", "width": 800, "height": 600, "mode": "RGB"}
```

Global: `--quiet` silences the per-file lines. Every error is a plain
message on stderr with a non-zero exit code.

## Batch jobs

`pixbatch batch JOB.json` runs a JSON job file: a list of steps, each with
`op`, `input`, `output`, and `params`. A step whose `input` contains glob
characters (`*`, `?`, `[`) runs once per matching file, and its `output` is
then a directory; file names are kept (a `convert` step with a `format`
param also swaps the extension). The runner prints one line per finished
file and stops at the first error with a non-zero exit code.

```json
[
  {"op": "resize", "input": "photos/hero.png", "output": "web/hero.png",
   "params": {"width": 1200}},
  {"op": "thumb", "input": "photos/*.png", "output": "web/thumbs",
   "params": {"size": 128}},
  {"op": "convert", "input": "photos/*.png", "output": "web/webp",
   "params": {"format": "webp", "quality": 80}},
  {"op": "watermark", "input": "web/hero.png", "output": "web/hero-marked.png",
   "params": {"text": "PixBatch", "position": "br", "opacity": 160}}
]
```

Ops: `resize`, `crop`, `convert`, `watermark`, `thumb`, `info`. Params use
the same names as the command-line flags (`width`, `height`, `fit`,
`keep_aspect`, `x`, `y`, `gravity`, `format`, `quality`, `text`,
`position`, `opacity`, `size`).

## Handling rules

- EXIF orientation is applied on load, so phone photos come out upright.
- Saving to JPEG flattens transparency onto white. Palette images work.
- An explicit `--format` beats the output file extension.

## Design rules

- **Small.** One dependency, a handful of single-purpose modules.
- **Fast.** No editor startup, no UI; each command does one job and exits.
- **Scriptable.** Plain flags in, JSON out where it matters, exit codes
  that tell the truth, one line per finished file in batch mode.
- **Non-destructive.** PixBatch never edits a file in place. Output is
  always written to the separate output path you name; your input file is
  only ever read. A distinct existing output can be replaced. A glob step
  rejects overlapping inputs or duplicate output paths before it writes.
  Earlier steps in the same job can still supply inputs to later steps.

## License

MIT. See `LICENSE`.
