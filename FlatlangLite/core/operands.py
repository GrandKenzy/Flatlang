"""Resolución compartida de patrones, definiciones y reservas de DATA."""

from .bits import BitBuffer, append_literal
from .data import DataTable
from .definitions import DefinitionTable, valid_name
from .errors import FlatLangError


def resolve_bits(
    operand: str, definitions: DefinitionTable, data: DataTable, line_number: int
) -> BitBuffer:
    definition = definitions.find(operand)
    if definition is not None:
        return definition.bits
    data_entry = data.find(operand)
    if data_entry is not None:
        return data_entry.initial_bits
    if valid_name(operand):
        raise FlatLangError(f"línea {line_number}: etiqueta no definida: {operand}")
    bits = BitBuffer()
    append_literal(bits, operand, line_number)
    return bits
