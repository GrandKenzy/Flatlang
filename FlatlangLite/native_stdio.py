"""Adaptador del prototipo a printf de la biblioteca C del sistema."""

import ctypes
import os


def printf_error(message: str) -> None:
    runtime = ctypes.CDLL("msvcrt.dll") if os.name == "nt" else ctypes.CDLL(None)
    printf = runtime.printf
    printf.argtypes = [ctypes.c_char_p]
    printf.restype = ctypes.c_int
    fflush = runtime.fflush
    fflush.argtypes = [ctypes.c_void_p]
    fflush.restype = ctypes.c_int
    # El mensaje es un argumento de datos del formato fijo.
    printf(b"%s\n", ctypes.c_char_p(message.encode("utf-8")))
    fflush(None)
