"""Reservas de DATA y sus valores iniciales de anchura exacta."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer, append_literal
from .definitions import DefinitionTable, valid_name
from .errors import FlatLangError


@dataclass(slots=True)
class DataReservation:
    name: str
    width_bits: int
    initial_bits: BitBuffer
    value_bits: int


@dataclass(slots=True)
class PushRecord:
    name: str
    bit_offset: int
    width_bits: int


@dataclass(slots=True)
class DataTable:
    entries: list[DataReservation] = field(default_factory=list)
    pushes: list[PushRecord] = field(default_factory=list)

    def find(self, name: str) -> DataReservation | None:
        for entry in self.entries:
            if entry.name == name:
                return entry
        return None

    def add(self, entry: DataReservation, line_number: int) -> None:
        if self.find(entry.name) is not None:
            raise FlatLangError(f"línea {line_number}: reserva repetida: {entry.name}")
        self.entries.append(entry)

    def push(self, name: str, output: BitBuffer, line_number: int) -> None:
        entry = self.find(name)
        if entry is None:
            raise FlatLangError(f"línea {line_number}: espacio no definido: {name}")
        self.pushes.append(PushRecord(name, output.bit_length, entry.width_bits))
        output.append_pattern(entry.initial_bits)


def width_of(token: str, definitions: DefinitionTable, line_number: int) -> int:
    definition = definitions.find(token)
    if definition is not None:
        if definition.bits.bit_length == 0:
            raise FlatLangError(f"línea {line_number}: un espacio requiere al menos un bit")
        return definition.bits.bit_length

    pattern = BitBuffer()
    append_literal(pattern, token, line_number)
    return pattern.bit_length


@dataclass(slots=True)
class ParsedValue:
    bits: BitBuffer
    natural_bits: int


def decimal_bits(token: str, width: int, line_number: int) -> ParsedValue:
    if not token or any(char < "0" or char > "9" for char in token):
        raise FlatLangError(f"línea {line_number}: valor de DATA no admitido: {token}")

    # Entero sin signo en bytes little endian; no depende de enteros grandes de Python.
    value = bytearray([0])
    for digit in token:
        carry = ord(digit) - ord("0")
        for index in range(len(value)):
            product = value[index] * 10 + carry
            value[index] = product & 0xFF
            carry = product >> 8
        if carry:
            value.append(carry)

    byte_width = 1
    while byte_width < len(value):
        byte_width <<= 1
    natural_bits = byte_width << 3
    if natural_bits > width:
        raise FlatLangError(f"línea {line_number}: {token} ocupa {natural_bits} bits; no cabe en {width} bits")

    bits = BitBuffer()
    for bit_index in range(width - 1, -1, -1):
        byte_index = bit_index >> 3
        bit = (value[byte_index] >> (bit_index & 7)) & 1 if byte_index < len(value) else 0
        bits.append_bit(bit)
    return ParsedValue(bits, natural_bits)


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
