"""Proyecto de referencia y utilidades independientes del compilador."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "v1"
INPUT_NAMES = ("linker", "data.flang", "core.flang", "orquestador.flang", "code.flang")


def copy_project(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for name in INPUT_NAMES:
        shutil.copyfile(FIXTURE / name, directory / name)
    return directory / "linker"


def expected_project():
    return json.loads((FIXTURE / "expected.json").read_text(encoding="utf-8"))


def pack_bits(bits: str) -> bytes:
    """Referencia basada en strings e int para contrastar las máscaras del núcleo."""
    padded = bits + "0" * (-len(bits) % 8)
    return bytes(int(padded[index:index + 8], 2) for index in range(0, len(padded), 8))


def run_project_cli(linker: Path, *arguments, cwd: Path):
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "main.py"), str(linker),
         *(str(argument) for argument in arguments)],
        cwd=cwd, env=environment,
        capture_output=True, text=True, encoding="utf-8", timeout=15,
    )
