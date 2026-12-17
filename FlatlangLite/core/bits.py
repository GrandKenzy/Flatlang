"""Patrones empaquetados con longitud exacta en bits."""

from __future__ import annotations

from dataclasses import dataclass, field

from .errors import FlatLangError


HEX_DIGITS = "0123456789abcdefABCDEF"


@dataclass(slots=True)
class BitBuffer:
    # El último byte puede tener bits de relleno. bit_length es la longitud real.
    data: bytearray = field(default_factory=bytearray)
    bit_length: int = 0

    def append_bit(self, bit: int) -> None:
        byte_index = self.bit_length >> 3
        if byte_index == len(self.data):
            self.data.append(0)
        if bit:
            self.data[byte_index] |= 1 << (7 - (self.bit_length & 7))
        self.bit_length += 1

    def append_byte(self, value: int) -> None:
        for shift in range(7, -1, -1):
            self.append_bit((value >> shift) & 1)

    def append_pattern(self, pattern: BitBuffer) -> None:
        for index in range(pattern.bit_length):
            bit = (pattern.data[index >> 3] >> (7 - (index & 7))) & 1
            self.append_bit(bit)

    def replace_pattern(
        self, offset: int, pattern: BitBuffer, line_number: int
    ) -> None:
        if offset < 0 or offset > self.bit_length - pattern.bit_length:
            raise FlatLangError(f"línea {line_number}: reemplazo fuera del buffer")
        source = pattern.data
        if source is self.data:
            source = bytearray(source)
        for index in range(pattern.bit_length):
            bit = (source[index >> 3] >> (7 - (index & 7))) & 1
            target = offset + index
            mask = 1 << (7 - (target & 7))
            byte_index = target >> 3
            self.data[byte_index] = (
                (self.data[byte_index] & (0xFF ^ mask)) | (mask if bit else 0)
            )


def valid_literal(token: str) -> bool:
    if token.startswith("0x"):
        return len(token) > 2 and all(char in HEX_DIGITS for char in token[2:])
    return bool(token) and all(char in "01" for char in token)


def append_literal(target: BitBuffer, token: str, line_number: int) -> None:
    if not valid_literal(token):
        reason = "hexadecimal inválido" if token.startswith("0x") else "bits inválidos"
        raise FlatLangError(f"línea {line_number}: {reason}: {token}")
    if token.startswith("0x"):
        for char in token[2:]:
            nibble = HEX_DIGITS.index(char.lower())
            for shift in (3, 2, 1, 0):
                target.append_bit((nibble >> shift) & 1)
        return

    for char in token:
        target.append_bit(char == "1")
