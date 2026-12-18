"""End-to-end tests for the PixBatch CLI. Images are made with Pillow."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from pixbatch.cli import main

ROOT = Path(__file__).resolve().parent.parent


def make_image(path: Path, size=(120, 80), mode="RGB", color=(200, 30, 30)):
    img = Image.new(mode, size, color)
    img.save(path)
    return path


def open_size(path: Path):
    with Image.open(path) as img:
        return img.size


def test_resize_contain(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    assert main(["resize", str(src), str(out), "--width", "60", "--height", "60"]) == 0
    assert open_size(out) == (60, 40)


def test_resize_cover(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    rc = main(["resize", str(src), str(out), "--width", "50", "--height", "50",
               "--fit", "cover"])
    assert rc == 0
    assert open_size(out) == (50, 50)


def test_resize_width_only_keeps_aspect(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    assert main(["resize", str(src), str(out), "--width", "30"]) == 0
    assert open_size(out) == (30, 20)


def test_crop_box(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    rc = main(["crop", str(src), str(out), "--x", "10", "--y", "5",
               "--width", "40", "--height", "30"])
    assert rc == 0
    assert open_size(out) == (40, 30)


def test_crop_gravity_center(tmp_path):
    src = make_image(tmp_path / "in.png", size=(100, 100))
    out = tmp_path / "out.png"
    rc = main(["crop", str(src), str(out), "--width", "40", "--height", "40",
               "--gravity", "center"])
    assert rc == 0
    assert open_size(out) == (40, 40)


def test_crop_out_of_bounds_fails(tmp_path, capsys):
    src = make_image(tmp_path / "in.png", size=(50, 50))
    out = tmp_path / "out.png"
    rc = main(["crop", str(src), str(out), "--x", "40", "--y", "0",
               "--width", "40", "--height", "10"])
    assert rc == 1
    assert "error" in capsys.readouterr().err


def test_convert_png_to_jpeg(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.jpg"
    assert main(["convert", str(src), str(out)]) == 0
    with Image.open(out) as img:
        assert img.format == "JPEG"


def test_convert_explicit_format_wins_over_extension(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"  # .png name, but --format says jpeg
    rc = main(["convert", str(src), str(out), "--format", "jpeg"])
    assert rc == 0
    with Image.open(out) as img:
        assert img.format == "JPEG"


def test_convert_webp_with_quality(tmp_path):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.webp"
    assert main(["convert", str(src), str(out), "--quality", "50"]) == 0
    with Image.open(out) as img:
        assert img.format == "WEBP"


def test_rgba_flattened_on_white_for_jpeg(tmp_path):
    src = tmp_path / "in.png"
    img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))  # fully transparent
    img.save(src)
    out = tmp_path / "out.jpg"
    assert main(["convert", str(src), str(out)]) == 0
    with Image.open(out) as flat:
        r, g, b = flat.convert("RGB").getpixel((5, 5))
    assert r > 240 and g > 240 and b > 240  # white, not black


def test_palette_image_to_jpeg(tmp_path):
    src = tmp_path / "in.png"
    Image.new("RGB", (16, 16), (10, 200, 10)).convert("P").save(src)
    out = tmp_path / "out.jpg"
    assert main(["convert", str(src), str(out)]) == 0
    with Image.open(out) as img:
        assert img.mode == "RGB"


def test_exif_orientation_applied(tmp_path):
    src = tmp_path / "in.jpg"
    img = Image.new("RGB", (40, 20), (0, 0, 200))
    exif = Image.Exif()
    exif[274] = 6  # rotate 90 CW when displayed
    img.save(src, exif=exif)
    out = tmp_path / "out.jpg"
    assert main(["convert", str(src), str(out)]) == 0
    assert open_size(out) == (20, 40)  # swapped by orientation


def test_watermark_changes_pixels(tmp_path):
    src = make_image(tmp_path / "in.png", size=(200, 100), color=(0, 0, 0))
    out = tmp_path / "out.png"
    rc = main(["watermark", str(src), str(out), "--text", "Hi",
               "--position", "br", "--opacity", "255", "--size", "30"])
    assert rc == 0
    with Image.open(src) as a, Image.open(out) as b:
        assert a.convert("RGB").tobytes() != b.convert("RGB").tobytes()


def test_watermark_bad_opacity_fails(tmp_path, capsys):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    rc = main(["watermark", str(src), str(out), "--text", "x",
               "--opacity", "999"])
    assert rc == 1
    assert "error" in capsys.readouterr().err


def test_thumb_is_square(tmp_path):
    src = make_image(tmp_path / "in.png", size=(160, 90))
    out = tmp_path / "out.png"
    assert main(["thumb", str(src), str(out), "--size", "48"]) == 0
    assert open_size(out) == (48, 48)


def test_info_prints_json(tmp_path, capsys):
    src = make_image(tmp_path / "in.png", size=(33, 21))
    assert main(["info", str(src)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"format": "PNG", "width": 33, "height": 21, "mode": "RGB"}


def test_missing_input_fails(tmp_path, capsys):
    rc = main(["info", str(tmp_path / "nope.png")])
    assert rc == 1
    assert "not found" in capsys.readouterr().err


def _write_job(tmp_path: Path, steps) -> Path:
    job = tmp_path / "job.json"
    job.write_text(json.dumps(steps), encoding="utf-8")
    return job


def test_batch_runs_steps(tmp_path, capsys):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "small.png"
    job = _write_job(tmp_path, [
        {"op": "resize", "input": str(src), "output": str(out),
         "params": {"width": 40}},
    ])
    assert main(["batch", str(job)]) == 0
    assert open_size(out) == (40, 27)
    assert "->" in capsys.readouterr().out


def test_batch_glob_step(tmp_path):
    in_dir = tmp_path / "in"
    in_dir.mkdir()
    for name in ("a.png", "b.png"):
        make_image(in_dir / name, size=(80, 40))
    out_dir = tmp_path / "thumbs"
    job = _write_job(tmp_path, [
        {"op": "thumb", "input": str(in_dir / "*.png"),
         "output": str(out_dir), "params": {"size": 16}},
    ])
    assert main(["batch", str(job)]) == 0
    assert open_size(out_dir / "a.png") == (16, 16)
    assert open_size(out_dir / "b.png") == (16, 16)


def test_batch_glob_convert_swaps_extension(tmp_path):
    in_dir = tmp_path / "in"
    in_dir.mkdir()
    make_image(in_dir / "a.png")
    out_dir = tmp_path / "out"
    job = _write_job(tmp_path, [
        {"op": "convert", "input": str(in_dir / "*.png"),
         "output": str(out_dir), "params": {"format": "webp"}},
    ])
    assert main(["batch", str(job)]) == 0
    with Image.open(out_dir / "a.webp") as img:
        assert img.format == "WEBP"


def test_batch_stops_on_first_error(tmp_path, capsys):
    src = make_image(tmp_path / "in.png")
    never = tmp_path / "never.png"
    job = _write_job(tmp_path, [
        {"op": "resize", "input": str(tmp_path / "missing.png"),
         "output": str(tmp_path / "x.png"), "params": {"width": 10}},
        {"op": "thumb", "input": str(src), "output": str(never),
         "params": {"size": 8}},
    ])
    assert main(["batch", str(job)]) == 1
    assert "step 1" in capsys.readouterr().err
    assert not never.exists()  # second step never ran


def test_quiet_suppresses_line(tmp_path, capsys):
    src = make_image(tmp_path / "in.png")
    out = tmp_path / "out.png"
    assert main(["--quiet", "resize", str(src), str(out), "--width", "10"]) == 0
    assert capsys.readouterr().out == ""


def test_module_entry_point(tmp_path):
    src = make_image(tmp_path / "in.png", size=(10, 10))
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    proc = subprocess.run(
        [sys.executable, "-m", "pixbatch", "info", str(src)],
        capture_output=True, text=True, env=env, cwd=ROOT,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["width"] == 10

def test_convert_same_path_keeps_original(tmp_path, capsys):
    src = make_image(tmp_path / "source.png")
    original = src.read_bytes()
    assert main(["convert", str(src), str(src), "--format", "jpeg"]) == 1
    assert "output must differ from input" in capsys.readouterr().err
    assert src.read_bytes() == original


def test_glob_collision_checks_every_output_before_writing(tmp_path, capsys):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    files = [make_image(inputs / name) for name in
             ("first.png", "sample.jpg", "sample.png")]
    before = [path.read_bytes() for path in files]
    out = tmp_path / "out"
    job = _write_job(tmp_path, [
        {"op": "convert", "input": str(inputs / "*"), "output": str(out),
         "params": {"format": "webp"}},
    ])
    assert main(["batch", str(job)]) == 1
    assert "multiple inputs map to output" in capsys.readouterr().err
    assert not out.exists()
    assert [path.read_bytes() for path in files] == before


def test_glob_cannot_write_over_another_input(tmp_path, capsys):
    src = make_image(tmp_path / "source.jpg")
    other = make_image(tmp_path / "source.webp")
    before = [p.read_bytes() for p in (src, other)]
    job = _write_job(tmp_path, [
        {"op": "convert", "input": str(tmp_path / "source.*"),
         "output": str(tmp_path), "params": {"format": "webp"}},
    ])
    assert main(["batch", str(job)]) == 1
    assert "output overlaps a batch input" in capsys.readouterr().err
    assert [p.read_bytes() for p in (src, other)] == before


def test_batch_can_read_a_previous_step_output(tmp_path):
    src = make_image(tmp_path / "source.png")
    intermediate = tmp_path / "intermediate.jpg"
    output = tmp_path / "thumb.png"
    job = _write_job(tmp_path, [
        {"op": "convert", "input": str(src), "output": str(intermediate)},
        {"op": "thumb", "input": str(intermediate), "output": str(output),
         "params": {"size": 16}},
    ])
    assert main(["batch", str(job)]) == 0
    assert open_size(output) == (16, 16)


def test_failed_encode_keeps_distinct_existing_output(tmp_path, monkeypatch):
    src = make_image(tmp_path / "source.png", size=(20, 20))
    out = make_image(tmp_path / "existing.png", size=(10, 10))
    original = out.read_bytes()

    def fail_after_write(self, stream, **_kwargs):
        stream.write(b"incomplete")
        raise OSError("test encoder failure")

    with monkeypatch.context() as m:
        m.setattr(Image.Image, "save", fail_after_write)
        assert main(["convert", str(src), str(out)]) == 1
    assert out.read_bytes() == original
    assert not list(tmp_path.glob(".pixbatch-*"))
    assert main(["convert", str(src), str(out)]) == 0
    assert open_size(out) == (20, 20)


def test_output_alias_is_rejected(tmp_path, capsys):
    src = make_image(tmp_path / "original.png")
    alias = tmp_path / "alias.png"
    try:
        alias.hardlink_to(src)
    except OSError as exc:
        pytest.skip(f"hard links are not supported here: {exc}")
    original = src.read_bytes()
    assert main(["convert", str(src), str(alias), "--format", "jpeg"]) == 1
    assert "output must differ" in capsys.readouterr().err
    assert src.samefile(alias)
    assert src.read_bytes() == original


@pytest.mark.skipif(os.name != "nt", reason="Windows path case check")
def test_output_case_variant_keeps_original(tmp_path, capsys):
    src = make_image(tmp_path / "Mixed.png")
    variant = src.with_name("mixed.png")
    if not variant.exists():
        pytest.skip("test directory is case-sensitive")
    original = src.read_bytes()
    assert main(["convert", str(src), str(variant), "--format", "jpeg"]) == 1
    assert "output must differ" in capsys.readouterr().err
    assert src.read_bytes() == original
