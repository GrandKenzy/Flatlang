"""Conversión de valores de DATA a bytes y bits exactos."""

from dataclasses import dataclass

from .bits import BitBuffer, append_literal
from .errors import FlatLangError
from .numbers import number_bits, parse_unsigned


@dataclass(slots=True)
class ParsedValue:
    bits: BitBuffer
    natural_bits: int


def decimal_bits(token: str, width: int, line_number: int) -> ParsedValue:
    number = parse_unsigned(token, base=10)
    if number.natural_bits == 0:
        raise FlatLangError(f"línea {line_number}: valor de DATA no admitido: {token}")
    natural_bits = number.natural_bits
    if natural_bits > width:
        raise FlatLangError(f"línea {line_number}: {token} ocupa {natural_bits} bits; no cabe en {width} bits")

    return ParsedValue(number_bits(number, width), natural_bits)


def string_bits(token: str, width: int, line_number: int) -> ParsedValue:
    bits = BitBuffer()
    index = 1
    while index < len(token):
        char = token[index]
        if char == '"':
            if index != len(token) - 1:
                raise FlatLangError(f"línea {line_number}: texto después del string")
            natural_bits = bits.bit_length
            if natural_bits > width:
                raise FlatLangError(f"línea {line_number}: string de {natural_bits} bits no cabe en {width} bits")
            while bits.bit_length < width:
                bits.append_bit(0)
            return ParsedValue(bits, natural_bits)
        if char == "\\":
            index += 1
            if index == len(token) or token[index] not in ('"', "\\"):
                raise FlatLangError(f"línea {line_number}: escape de string no admitido")
            char = token[index]
        codepoint = ord(char)
        if codepoint > 255:
            raise FlatLangError(f"línea {line_number}: carácter fuera de Latin-1: {char}")
        bits.append_byte(codepoint)
        index += 1
    raise FlatLangError(f"línea {line_number}: string sin cierre")


def initial_value(token: str, width: int, line_number: int) -> ParsedValue:
    if token.startswith('b"'):
        if not token.endswith('"'):
            raise FlatLangError(f"línea {line_number}: literal de bits sin cierre")
        bits = BitBuffer()
        append_literal(bits, token[2:-1], line_number)
        if bits.bit_length != width:
            raise FlatLangError(
                f"línea {line_number}: el valor tiene {bits.bit_length} bits; se reservaron {width}"
            )
        return ParsedValue(bits, bits.bit_length)
    if token.startswith('"'):
        return string_bits(token, width, line_number)
    return decimal_bits(token, width, line_number)
