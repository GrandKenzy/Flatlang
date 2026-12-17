"""Lectura de definiciones exactas y emisores de CORE."""

from typing import Iterable

from .bits import BitBuffer, append_literal
from .definitions import DefinitionTable, valid_name
from .emitters import EmitterTable, parse_emitter
from .errors import FlatLangError
from .source import content_lines


def parse_core(lines: Iterable[str]) -> tuple[DefinitionTable, EmitterTable]:
    definitions = DefinitionTable()
    emitters = EmitterTable()
    for source_line in content_lines(lines):
        line_number, line = source_line.line_number, source_line.text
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
