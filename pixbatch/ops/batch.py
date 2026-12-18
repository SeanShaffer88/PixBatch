"""Batch: run a JSON job file of steps.

Job format: a list of steps, or {"steps": [...]}. Each step:
{"op": "resize", "input": "in.png", "output": "out.png", "params": {...}}

A step whose input contains glob characters (* ? [) runs once per match;
its output is then a directory, and file names are kept (convert steps
with a format param also swap the extension). Stops on the first error.
"""

from __future__ import annotations

import glob as glob_module
import json
from pathlib import Path

from ..errors import PixBatchError
from ..imaging import FORMAT_TO_EXT, check_separate_output, resolve_format
from . import convert, crop, info, resize, thumb, watermark

OPS = {
    "resize": resize.run,
    "crop": crop.run,
    "convert": convert.run,
    "watermark": watermark.run,
    "thumb": thumb.run,
    "info": info.run,
}

GLOB_CHARS = "*?["


def _run_step(step: dict, quiet: bool) -> None:
    op = step.get("op")
    if op not in OPS:
        raise PixBatchError(f"unknown op: {op}")
    if "input" not in step:
        raise PixBatchError(f"step for op {op} has no input")
    params = step.get("params", {})
    pattern = str(step["input"])
    if any(c in pattern for c in GLOB_CHARS):
        files = sorted(glob_module.glob(pattern))
        if not files:
            raise PixBatchError(f"no files match: {pattern}")
        if "output" not in step:
            raise PixBatchError(f"glob step for op {op} has no output directory")
        out_dir = Path(step["output"])
        plan = []
        outputs = set()
        source_paths = {Path(f).resolve() for f in files}
        source_ids = {(st.st_dev, st.st_ino) for st in (Path(f).stat() for f in files)}
        for f in files:
            name = Path(f).name
            if op == "convert" and params.get("format"):
                pil_fmt = resolve_format(name, params["format"])
                name = str(Path(name).with_suffix(FORMAT_TO_EXT[pil_fmt]))
            out = out_dir / name
            if op != "info":
                check_separate_output(Path(f), out)
                key = out.resolve()
                if key in outputs:
                    raise PixBatchError(f"multiple inputs map to output: {out}")
                if key in source_paths:
                    raise PixBatchError(f"output overlaps a batch input: {out}")
                try:
                    st = out.stat()
                except FileNotFoundError:
                    pass
                else:
                    if (st.st_dev, st.st_ino) in source_ids:
                        raise PixBatchError(f"output overlaps a batch input: {out}")
                outputs.add(key)
            plan.append((f, out))
        for f, out in plan:
            OPS[op](f, str(out), params)
            if not quiet:
                print(f"{f} -> {out}")
    else:
        if op != "info" and "output" not in step:
            raise PixBatchError(f"step for op {op} has no output")
        OPS[op](pattern, step.get("output"), params)
        if not quiet and op != "info":
            print(f"{pattern} -> {step['output']}")


def run_batch(job_path: str, quiet: bool = False) -> int:
    """Run all steps in the job file. Returns the number of steps done."""
    p = Path(job_path)
    if not p.is_file():
        raise PixBatchError(f"job file not found: {job_path}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PixBatchError(f"bad JSON in {job_path}: {exc}") from exc
    steps = data.get("steps") if isinstance(data, dict) else data
    if not isinstance(steps, list):
        raise PixBatchError("job file must be a list of steps")
    for i, step in enumerate(steps, start=1):
        try:
            _run_step(step, quiet)
        except PixBatchError as exc:
            raise PixBatchError(f"step {i} ({step.get('op')}): {exc}") from exc
        except Exception as exc:
            raise PixBatchError(
                f"step {i} ({step.get('op')}): {exc}"
            ) from exc
    return len(steps)
