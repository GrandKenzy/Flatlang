"""Linker del prototipo para DATA, CORE, ORCH y CODE."""

from typing import Iterable
from pathlib import Path

from .code_parser import parse_code
from .compilation import Compilation
from .core_parser import parse_core
from .data_parser import parse_data
from .errors import FlatLangError
from .orchestrator import OrchestratorParser
from .source import content_lines


LINK_ORDER = ("DATA", "CORE", "ORCH", "CODE")


def compile_sources(
    data_lines: Iterable[str],
    core_lines: Iterable[str],
    orch_lines: Iterable[str],
    code_lines: Iterable[str],
    *,
    base_dir: Path | None = None,
    dependencies: list[Path] | None = None,
) -> Compilation:
    """Linkea las fuentes posicionales DATA, CORE, ORCH y CODE."""
    # El linker recibe y carga DATA primero; resuelve sus nombres después de leer CORE.
    definitions, emitters = parse_core(core_lines)
    data, pushed = parse_data(data_lines, definitions)

    orchestrator = OrchestratorParser(definitions, emitters, data, base_dir, dependencies)
    try:
        for source_line in content_lines(orch_lines):
            orchestrator.consume(source_line.text, source_line.line_number)
        tables, rules, points = orchestrator.finish()
    except FlatLangError as exc:
        raise FlatLangError(f"ORCH.flang: {exc}") from exc

    code = parse_code(code_lines, rules, points, tables)
    return Compilation(code, data, pushed, tables, rules, points)
