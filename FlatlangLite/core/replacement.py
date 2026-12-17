"""Offsets y reemplazo de campos dentro de la instrucción CODE actual."""

from .bits import BitBuffer
from .errors import FlatLangError


MAX_BIT_OFFSET = 0xFFFFFFFFFFFFFFFF


def parse_offset(token: str) -> int:
    """Metadato uint64 decimal con detección de desbordamiento antes de multiplicar."""
    if not token:
        raise FlatLangError("REPLACE requiere un offset decimal no negativo")
    value = 0
    for char in token:
        digit = ord(char) - ord("0")
        if digit < 0 or digit > 9:
            raise FlatLangError("REPLACE requiere un offset decimal no negativo")
        if value > (MAX_BIT_OFFSET - digit) // 10:
            raise FlatLangError("el offset de REPLACE excede 64 bits")
        value = value * 10 + digit
    return value


def replace_bits(
    output: BitBuffer,
    instruction_start: int,
    width: int,
    offset: int,
    pattern: BitBuffer,
    line_number: int,
) -> None:
    """Valida el dato y el rango antes de modificar un bit del destino."""
    if pattern.bit_length != width:
        raise FlatLangError(
            f"ORCH, línea {line_number}: REPLACE espera {width} bits; "
            f"recibió {pattern.bit_length}"
        )
    current_width = output.bit_length - instruction_start
    if offset < 0 or width > current_width or offset > current_width - width:
        raise FlatLangError(
            f"ORCH, línea {line_number}: REPLACE fuera de la instrucción actual; "
            f"offset {offset}, ancho {width}, emitidos {current_width} bits"
        )
    output.replace_pattern(instruction_start + offset, pattern, line_number)
