"""Orden explícito de los bytes al insertar un patrón en el binario."""

from .bits import BitBuffer
from .errors import FlatLangError


ORDER_RAW = 0
ORDER_BE = 1
ORDER_LE = 2


def append_ordered(
    output: BitBuffer, pattern: BitBuffer, order: int, line_number: int
) -> None:
    if order == ORDER_RAW:
        output.append_pattern(pattern)
        return
    if pattern.bit_length & 7:
        raise FlatLangError(
            f"ORCH, línea {line_number}: LE/BE requiere bytes completos; "
            f"recibió {pattern.bit_length} bits"
        )
    if order == ORDER_BE:
        output.append_pattern(pattern)
    elif order == ORDER_LE:
        for index in range((pattern.bit_length >> 3) - 1, -1, -1):
            output.append_byte(pattern.data[index])
    else:
        raise FlatLangError(f"orden de bytes desconocido: {order}")
