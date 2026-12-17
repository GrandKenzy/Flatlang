"""Deterministic table-only package generation; no RULE/POINT/CODE execution."""

from pathlib import Path

from .bits import BitBuffer, append_literal, valid_literal
from .fmem_format import HEADER, INDEX, MAGIC, MISSING, STRING, TABLE, U64, VERSION
from .index import StringIndex
from .source import content_lines
from .table_parser import TableParser
from .errors import FlatLangError


def encode_catalog(catalog):
    strings = []
    names = StringIndex()

    def intern(text):
        sid = names.find(text)
        if sid < 0:
            sid = len(strings)
            names.insert(text, sid)
            strings.append(text)
        return sid

    for table in catalog.tables:
        intern(table.name)
        for column in table.columns:
            intern(column)
        for row in table.rows:
            for cell in row:
                intern(cell)
    table_offset = HEADER.size + len(strings) * STRING.size
    output = bytearray(table_offset + len(catalog.tables) * TABLE.size)

    def integer(value):
        output.extend(U64.pack(value))

    for table_id, table in enumerate(catalog.tables):
        columns = len(table.columns)
        column_offset = len(output)
        for column in table.columns:
            integer(names.find(column))
        cell_offset = len(output)
        for row in table.rows:
            for cell in row:
                integer(names.find(cell))
        index_offset = len(output)
        output.extend(b"\0" * (columns * INDEX.size))
        for column in range(columns):
            index = StringIndex()
            for row_id, row in enumerate(table.rows):
                index.insert(row[column], row_id)
            INDEX.pack_into(output, index_offset + column * INDEX.size, len(output), len(index.values))
            for row_id in index.values:
                integer(row_id if row_id >= 0 else MISSING)
        TABLE.pack_into(output, table_offset + table_id * TABLE.size,
                        names.find(table.name), columns, len(table.rows),
                        column_offset, cell_offset, index_offset)
    for sid, text in enumerate(strings):
        encoded = text.encode("ascii")
        text_offset = len(output)
        output.extend(encoded + b"\0")
        bit_offset, bit_count = 0, MISSING
        if valid_literal(text):
            pattern = BitBuffer()
            append_literal(pattern, text, 0)
            bit_offset, bit_count = len(output), pattern.bit_length
            output.extend(pattern.data)
        STRING.pack_into(output, HEADER.size + sid * STRING.size,
                         text_offset, len(encoded), bit_offset, bit_count)
    HEADER.pack_into(output, 0, MAGIC, VERSION, 0, len(output),
                     len(catalog.tables), len(strings), HEADER.size, table_offset, 0)
    return bytes(output)


def build_memory(paths):
    paths = list(paths)
    if not paths:
        raise FlatLangError("se requieren fuentes de tablas")
    parser = TableParser()
    for path in paths:
        with Path(path).open("r", encoding="utf-8") as source:
            for line in content_lines(source):
                parser.consume(line.text, line.line_number)
        # A source cannot leave a table open for a later file to finish.
        parser.finish()
    return encode_catalog(parser.finish())
