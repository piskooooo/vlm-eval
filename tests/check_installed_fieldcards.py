"""Replay Field Cards with a non-editable installation: venv/bin/python -I -B this_file."""

import importlib
import importlib.metadata
import json
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_origin(origin, install_dirs, source):
    origin = Path(origin).resolve()
    if origin.is_relative_to(Path(source).resolve()):
        raise ValueError("package resolves inside the source checkout")
    if not any(origin.is_relative_to(Path(p).resolve()) for p in install_dirs):
        raise ValueError("package does not resolve inside the installation")

    checkout = Path(source) / "src/vlm_eval"
    installed = origin.parent
    expected = {p.relative_to(checkout) for p in checkout.rglob("*.py") if p.is_file()}
    actual = {p.relative_to(installed) for p in installed.rglob("*.py") if p.is_file()}
    for path in sorted(expected | actual):
        if path not in actual:
            raise ValueError(f"missing installed file: {path}")
        if path not in expected:
            raise ValueError(f"extra installed file: {path}")
        if not (installed / path).resolve().is_relative_to(installed):
            raise ValueError(f"file resolves outside installed package: {path}")
        if (installed / path).read_bytes() != (checkout / path).read_bytes():
            raise ValueError(f"installed file differs from checkout: {path}")


def main():
    if not sys.flags.isolated or sys.prefix == sys.base_prefix:
        sys.exit("Run with a virtual environment's Python and -I.")
    try:
        module = importlib.import_module("vlm_eval")
        origin = Path(module.__file__).resolve()
        check_origin(origin, [sysconfig.get_path(k) for k in ("purelib", "platlib")], ROOT)
        dist = importlib.metadata.distribution("vlm-eval")
        if not any(str(f) == "vlm_eval/__init__.py" and
                   Path(dist.locate_file(f)).resolve() == origin for f in dist.files or ()):
            raise ValueError("import does not belong to the installed distribution")
        direct = json.loads(dist.read_text("direct_url.json") or "{}")
        if direct.get("dir_info", {}).get("editable", False):
            raise ValueError("editable installations are not supported")
    except (ValueError, ModuleNotFoundError, importlib.metadata.PackageNotFoundError) as exc:
        sys.exit(str(exc))
    print(f"Installed vlm-eval {dist.version}: {origin}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "examples/replay_fieldcards.py")],
            cwd=tmp, check=False,
        )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
