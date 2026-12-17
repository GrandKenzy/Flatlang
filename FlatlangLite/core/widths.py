"""Resolución de anchos compartida entre DATA y los inmediatos de ORCH."""

from .bits import BitBuffer, append_literal
from .definitions import DefinitionTable
from .errors import FlatLangError


def width_of(token: str, definitions: DefinitionTable, line_number: int) -> int:
    definition = definitions.find(token)
    if definition is not None:
        width = definition.bits.bit_length
    elif token == "NLL":
        width = 0
    else:
        pattern = BitBuffer()
        append_literal(pattern, token, line_number)
        width = pattern.bit_length
    if width == 0:
        raise FlatLangError(f"línea {line_number}: un ancho requiere al menos un bit")
    return width


def immediate_width(token: str, definitions: DefinitionTable, line_number: int) -> int:
    width = width_of(token, definitions, line_number)
    if width < 8 or width & (width - 1):
        raise FlatLangError(
            f"línea {line_number}: IMM requiere un ancho de 8/16/32/64… bits; recibió {width}"
        )
    return width
