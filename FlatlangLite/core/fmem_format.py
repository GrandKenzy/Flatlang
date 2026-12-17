"""Portable FMEM v1 records: fixed little-endian integers and file offsets."""

from struct import Struct

from .errors import FlatLangError


MAGIC = b"FLMEM\0\r\n"
VERSION = 1
MISSING = (1 << 64) - 1
HEADER = Struct("<8sII6Q")
STRING = Struct("<4Q")
TABLE = Struct("<6Q")
INDEX = Struct("<2Q")
U64 = Struct("<Q")


def invalid(reason):
    raise FlatLangError("FMEM: " + reason)


class Package:
    __slots__ = ("data", "string_count", "table_count", "strings", "tables", "data_start")

    def __init__(self, data):
        self.data = data if isinstance(data, bytes) else bytes(data)
        data = self.data
        if len(data) < HEADER.size:
            invalid("cabecera incompleta")
        magic, version, flags, size, tables, strings, so, to, reserved = HEADER.unpack_from(data)
        if magic != MAGIC or version != VERSION or flags or reserved or size != len(data):
            invalid("cabecera, versión o tamaño inválido")
        if so != HEADER.size or to != so + strings * STRING.size:
            invalid("directorio inválido")
        self.string_count, self.table_count = strings, tables
        self.strings, self.tables = so, to
        self.data_start = to + tables * TABLE.size
        if self.data_start > len(data):
            invalid("directorio truncado")

    def span(self, offset, count, width=1):
        if offset < self.data_start or offset > len(self.data) or count > (len(self.data) - offset) // width:
            invalid("offset o longitud fuera del archivo")

    def integer(self, offset):
        return U64.unpack_from(self.data, offset)[0]

    def record(self, sid):
        if sid >= self.string_count:
            invalid("referencia de celda inválida")
        return STRING.unpack_from(self.data, self.strings + sid * STRING.size)

    def text(self, sid):
        offset, length, _, _ = self.record(sid)
        return self.data[offset:offset + length].decode("ascii")
