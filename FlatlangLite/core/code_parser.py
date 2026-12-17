"""Lectura de instrucciones CODE y ejecución de sus reglas."""

from typing import Iterable

from .bits import BitBuffer
from .errors import FlatLangError, ForcedError
from .execution import emit_program
from .rules import PointCatalog, RuleCatalog
from .source import content_lines
from .tables import TableCatalog


def parse_code(
    lines: Iterable[str], rules: RuleCatalog, points: PointCatalog, tables: TableCatalog
) -> BitBuffer:
    code = BitBuffer()
    for source_line in content_lines(lines):
        line_number, line = source_line.line_number, source_line.text
        tokens = line.split()
        rule = rules.find(tokens[0])
        if rule is None:
            raise FlatLangError(
                f"CODE.flang, línea {line_number}: regla no definida: {tokens[0]}. "
                "Se esperaba instrucción y sus slots"
            )
        try:
            position = emit_program(rule.program, tokens, code, tables, points)
            if position < len(tokens):
                raise FlatLangError(f"slot {position} inesperado en {rule.name}: {tokens[position]}")
        except ForcedError as exc:
            exc.code_line = line_number
            raise
        except FlatLangError as exc:
            raise FlatLangError(f"CODE.flang, línea {line_number}: {exc}") from exc

    return code
