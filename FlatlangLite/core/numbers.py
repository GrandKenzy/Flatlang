"""Enteros sin signo almacenados en bytes, con aritmética de tamaño acotado."""

from dataclasses import dataclass, field

from .bits import BitBuffer


@dataclass(slots=True)
class UnsignedNumber:
    # Los bytes significativos viven en orden little endian.
    # natural_bits == 0 señala un token que no representa un entero.
    data: bytearray = field(default_factory=bytearray)
    natural_bits: int = 0


def parse_unsigned(token: str, base: int = 0) -> UnsignedNumber:
    """base=0 reconoce decimal, 0x y 0b. base=10 conserva las reglas de DATA."""
    first = 0
    if base == 0:
        base = 10
        if token.startswith("0x"):
            base, first = 16, 2
        elif token.startswith("0b"):
            base, first = 2, 2
    if len(token) == first:
        return UnsignedNumber()

    data = bytearray([0])
    for index in range(first, len(token)):
        code = ord(token[index])
        if 48 <= code <= 57:
            digit = code - 48
        elif 65 <= code <= 70:
            digit = code - 65 + 10
        elif 97 <= code <= 102:
            digit = code - 97 + 10
        else:
            return UnsignedNumber()
        if digit >= base:
            return UnsignedNumber()
        carry = digit
        for byte_index in range(len(data)):
            product = data[byte_index] * base + carry
            data[byte_index] = product & 0xFF
            carry = product >> 8
        if carry:
            data.append(carry)

    byte_width = 1
    while byte_width < len(data):
        byte_width <<= 1
    return UnsignedNumber(data, byte_width << 3)


def number_bits(number: UnsignedNumber, width: int) -> BitBuffer:
    """Construye un patrón BE y completa a la izquierda con ceros."""
    if number.natural_bits == 0 or number.natural_bits > width:
        raise ValueError("el número requiere un ancho suficiente")
    bits = BitBuffer()
    for bit_index in range(width - 1, -1, -1):
        byte_index = bit_index >> 3
        bit = 0
        if byte_index < len(number.data):
            bit = (number.data[byte_index] >> (bit_index & 7)) & 1
        bits.append_bit(bit)
    return bits
