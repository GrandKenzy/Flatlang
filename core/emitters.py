"""Emisores de anchura fija para instrucciones de CODE y reglas."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer, append_literal
from .definitions import DefinitionTable, valid_name
from .data import DataTable
from .errors import FlatLangError


@dataclass(slots=True)
class Emitter:
    name: str
    width_bits: int


@dataclass(slots=True)
class EmitterTable:
    entries: list[Emitter] = field(default_factory=list)

    def find(self, name: str) -> Emitter | None:
        for entry in self.entries:
            if entry.name == name:
                return entry
        return None

    def add(self, name: str, width_bits: int, line_number: int) -> None:
        if self.find(name) is not None:
            raise FlatLangError(f"línea {line_number}: emisor repetido: {name}")
        self.entries.append(Emitter(name, width_bits))


def parse_emitter(
    tokens: list[str], definitions: DefinitionTable, table: EmitterTable, line_number: int
) -> None:
    if len(tokens) != 3 or tokens[0] != "EMISOR" or not valid_name(tokens[1]):
        raise FlatLangError(f"línea {line_number}: se esperaba EMISOR nombre ancho")
    name, width_token = tokens[1], tokens[2]
    if width_token == "NLL":
        width = 0
    else:
        definition = definitions.find(width_token)
        if definition is not None:
            width = definition.bits.bit_length
        else:
            pattern = BitBuffer()
            append_literal(pattern, width_token, line_number)
            width = pattern.bit_length
    table.add(name, width, line_number)


def emit_instruction(
    line: str,
    definitions: DefinitionTable,
    emitters: EmitterTable,
    data: DataTable,
    output: BitBuffer,
    line_number: int,
) -> None:
    tokens = line.split()
    if len(tokens) != 2:
        raise FlatLangError(f"línea {line_number}: se esperaba EMISOR bits en una línea")
    emitter = emitters.find(tokens[0])
    if emitter is None:
        raise FlatLangError(f"línea {line_number}: emisor no definido: {tokens[0]}")

    operand = tokens[1]
    definition = definitions.find(operand)
    if definition is not None:
        bits = definition.bits
    elif (data_entry := data.find(operand)) is not None:
        bits = data_entry.initial_bits
    elif valid_name(operand):
        raise FlatLangError(f"línea {line_number}: etiqueta no definida: {operand}")
    else:
        bits = BitBuffer()
        append_literal(bits, operand, line_number)

    if bits.bit_length != emitter.width_bits:
        raise FlatLangError(
            f"línea {line_number}: {emitter.name} espera {emitter.width_bits} bits; "
            f"recibió {bits.bit_length}"
        )
    output.append_pattern(bits)
