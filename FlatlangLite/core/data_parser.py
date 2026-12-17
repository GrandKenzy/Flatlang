"""Lectura de reservas y PUSH, separada de su almacenamiento."""

from typing import Iterable

from .bits import BitBuffer
from .data import DataReservation, DataTable
from .definitions import DefinitionTable, valid_name
from .errors import FlatLangError
from .source import content_lines
from .values import initial_value
from .widths import width_of


def parse_reservation(
    line: str, definitions: DefinitionTable, table: DataTable, line_number: int
) -> None:
    left, separator, right = line.partition("=")
    tokens = left.split()
    if (
        separator != "="
        or len(tokens) != 2
        or not valid_name(tokens[0])
        or tokens[0] == "PUSH"
        or not right.strip()
    ):
        raise FlatLangError(f"línea {line_number}: se esperaba nombre ancho = valor")
    name, width_token = tokens
    value_token = right.strip()
    width = width_of(width_token, definitions, line_number)
    initial = initial_value(value_token, width, line_number)
    table.add(DataReservation(name, width, initial.bits, initial.natural_bits), line_number)


def parse_data(
    lines: Iterable[str], definitions: DefinitionTable
) -> tuple[DataTable, BitBuffer]:
    data = DataTable()
    pushed = BitBuffer()
    for source_line in content_lines(lines):
        line_number, line = source_line.line_number, source_line.text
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
