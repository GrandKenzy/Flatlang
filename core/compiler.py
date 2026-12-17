"""Linker del prototipo para DATA, CORE, ORCH y CODE."""

from dataclasses import dataclass
from typing import Iterable

from .bits import BitBuffer, append_literal
from .data import DataTable, parse_reservation
from .definitions import DefinitionTable, valid_name
from .emitters import EmitterTable, parse_emitter
from .errors import FlatLangError
from .rules import OrchestratorParser, PointCatalog, RuleCatalog
from .slots import emit_body
from .source import strip_comment
from .tables import TableCatalog


LINK_ORDER = ("DATA", "CORE", "ORCH", "CODE")


@dataclass(slots=True)
class Compilation:
    code: BitBuffer
    data: DataTable
    pushed: BitBuffer
    tables: TableCatalog
    rules: RuleCatalog
    points: PointCatalog

    def binary(self) -> BitBuffer:
        output = BitBuffer()
        output.append_pattern(self.pushed)
        output.append_pattern(self.code)
        return output


def _content_lines(lines: Iterable[str]):
    for line_number, original in enumerate(lines, 1):
        line = strip_comment(original)
        if line:
            yield line_number, line


def _parse_core(lines: Iterable[str]) -> tuple[DefinitionTable, EmitterTable]:
    definitions = DefinitionTable()
    emitters = EmitterTable()
    for line_number, line in _content_lines(lines):
        try:
            tokens = line.split()
            if tokens[0] == "DEFINE":
                if len(tokens) != 3 or not valid_name(tokens[1]) or tokens[1] == "NLL":
                    raise FlatLangError("se esperaba DEFINE nombre bits")
                bits = BitBuffer()
                if tokens[2] != "NLL":
                    append_literal(bits, tokens[2], line_number)
                definitions.add(tokens[1], bits, line_number)
            elif tokens[0] == "EMISOR":
                parse_emitter(tokens, definitions, emitters, line_number)
            else:
                raise FlatLangError("se esperaba DEFINE o EMISOR")
        except FlatLangError as exc:
            raise FlatLangError(f"CORE.flang, línea {line_number}: {exc}") from exc
    return definitions, emitters


def _parse_data(
    lines: Iterable[str], definitions: DefinitionTable
) -> tuple[DataTable, BitBuffer]:
    data = DataTable()
    pushed = BitBuffer()
    for line_number, line in _content_lines(lines):
        try:
            if line.split()[0] == "PUSH":
                tokens = line.split()
                if len(tokens) != 2 or tokens[0] != "PUSH" or not valid_name(tokens[1]):
                    raise FlatLangError("se esperaba PUSH nombre")
                data.push(tokens[1], pushed, line_number)
            else:
                parse_reservation(line, definitions, data, line_number)
        except FlatLangError as exc:
            raise FlatLangError(f"DATA.flang, línea {line_number}: {exc}") from exc
    return data, pushed


def compile_sources(
    data_lines: Iterable[str],
    core_lines: Iterable[str],
    orch_lines: Iterable[str],
    code_lines: Iterable[str],
) -> Compilation:
    """Linkea las fuentes posicionales DATA, CORE, ORCH y CODE."""
    # El linker recibe y carga DATA primero; resuelve sus nombres después de leer CORE.
    definitions, emitters = _parse_core(core_lines)
    data, pushed = _parse_data(data_lines, definitions)

    orchestrator = OrchestratorParser(definitions, emitters, data)
    try:
        for line_number, line in _content_lines(orch_lines):
            orchestrator.consume(line, line_number)
        tables, rules, points = orchestrator.finish()
    except FlatLangError as exc:
        raise FlatLangError(f"ORCH.flang: {exc}") from exc

    code = BitBuffer()
    for line_number, line in _content_lines(code_lines):
        tokens = line.split()
        rule = rules.find(tokens[0])
        if rule is None:
            raise FlatLangError(
                f"CODE.flang, línea {line_number}: regla no definida: {tokens[0]}. "
                "Se esperaba instrucción y sus slots"
            )
        try:
            position = emit_body(rule.program, tokens, code)
            if position < len(tokens):
                raise FlatLangError(f"slot {position} inesperado en {rule.name}: {tokens[position]}")
        except FlatLangError as exc:
            raise FlatLangError(f"CODE.flang, línea {line_number}: {exc}") from exc

    return Compilation(code, data, pushed, tables, rules, points)
