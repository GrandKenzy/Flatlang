"""Validated views over one immutable package, including its prepared indexes."""

from collections.abc import Sequence

from .bits import BitBuffer, valid_literal
from .definitions import valid_name
from .errors import FlatLangError
from .fmem_format import INDEX, MISSING, TABLE, Package, invalid
from .index import StringIndex, string_hash


class PackedRows(Sequence):
    __slots__ = ("table",)

    def __init__(self, table):
        self.table = table

    def __len__(self):
        return self.table.row_count

    def __getitem__(self, row):
        if isinstance(row, slice):
            return [self[i] for i in range(*row.indices(len(self)))]
        if row < 0:
            row += len(self)
        if not 0 <= row < len(self):
            raise IndexError(row)
        return tuple(self.table.cell(row, col) for col in range(len(self.table.columns)))


class PackedTable:
    __slots__ = ("package", "name", "columns", "rows", "row_count", "cells", "indexes")

    def __init__(self, package, record):
        name, columns, rows, co, cells, indexes = record
        self.package = package
        self.name = package.text(name)
        self.columns = tuple(package.text(package.integer(co + i * 8)) for i in range(columns))
        self.row_count, self.cells, self.indexes = rows, cells, indexes
        self.rows = PackedRows(self)

    def column_index(self, column):
        try:
            return self.columns.index(column)
        except ValueError as exc:
            raise FlatLangError(f"columna no definida en {self.name}: {column}") from exc

    def cell_id(self, row, column):
        return self.package.integer(self.cells + (row * len(self.columns) + column) * 8)

    def cell(self, row, column):
        return self.package.text(self.cell_id(row, column))

    def pattern(self, row, column):
        _, _, offset, count = self.package.record(self.cell_id(row, column))
        if count == MISSING:
            return None
        return BitBuffer(memoryview(self.package.data)[offset:offset + (count + 7) // 8], count)

    def match_row(self, column, value):
        offset, capacity = INDEX.unpack_from(self.package.data, self.indexes + column * INDEX.size)
        if not capacity:
            return -1
        slot = string_hash(value) & (capacity - 1)
        for _ in range(capacity):
            row = self.package.integer(offset + slot * 8)
            if row == MISSING:
                return -1
            if self.cell(row, column) == value:
                return row
            slot = (slot + 1) & (capacity - 1)
        invalid("índice sin terminador")

    def first_match(self, column, value):
        row = self.match_row(column, value)
        return self.rows[row] if row >= 0 else None


def validate_strings(package):
    for sid in range(package.string_count):
        offset, length, bits, count = package.record(sid)
        package.span(offset, length + 1)
        raw = package.data[offset:offset + length]
        if not length or b"\0" in raw or package.data[offset + length]:
            invalid("cadena inválida")
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError:
            invalid("cadena no ASCII")
        literal = valid_literal(text)
        if not literal and not valid_name(text):
            invalid("celda inválida")
        if not literal:
            if count != MISSING or bits:
                invalid("palabra con payload binario")
            continue
        expected = (len(text) - 2) * 4 if text.startswith("0x") else len(text)
        if count != expected:
            invalid("ancho binario inválido")
        package.span(bits, (count + 7) // 8)
        # Check the packed payload without reconstructing a BitBuffer.
        for i in range(count):
            value = ((int(text[2 + i // 4], 16) >> (3 - i % 4)) & 1
                     if text.startswith("0x") else int(text[i]))
            if ((package.data[bits + i // 8] >> (7 - i % 8)) & 1) != value:
                invalid("payload binario no coincide con su texto")
        if count % 8 and package.data[bits + count // 8] & ((1 << (8 - count % 8)) - 1):
            invalid("relleno binario no nulo")


def decode_memory(data):
    package = Package(data)
    data = package.data
    validate_strings(package)
    tables = []
    names = StringIndex()
    for table_id in range(package.table_count):
        record = TABLE.unpack_from(data, package.tables + table_id * TABLE.size)
        name, columns, rows, co, cells, indexes = record
        if not valid_name(package.text(name)) or not columns:
            invalid("tabla o columnas inválidas")
        package.span(co, columns, 8)
        package.span(cells, rows * columns, 8)
        package.span(indexes, columns, INDEX.size)
        column_names = StringIndex()
        for column in range(columns):
            text = package.text(package.integer(co + column * 8))
            if not valid_name(text) or column_names.find(text) >= 0:
                invalid("columnas inválidas o repetidas")
            column_names.insert(text, column)
        for i in range(rows * columns):
            package.record(package.integer(cells + i * 8))
        table = PackedTable(package, record)
        if names.find(table.name) >= 0:
            invalid("tabla repetida")
        names.insert(table.name, table_id)
        for column in range(columns):
            offset, capacity = INDEX.unpack_from(data, indexes + column * INDEX.size)
            package.span(offset, capacity, 8)
            if (not rows and capacity) or (rows and (capacity < 8 or capacity & (capacity - 1))):
                invalid("capacidad de índice inválida")
            occupied = 0
            for slot in range(capacity):
                row = package.integer(offset + slot * 8)
                if row != MISSING:
                    if row >= rows:
                        invalid("fila de índice inválida")
                    occupied += 1
            if capacity and occupied >= capacity:
                invalid("índice lleno")
            for slot in range(capacity):
                row = package.integer(offset + slot * 8)
                if row != MISSING and table.match_row(column, table.cell(row, column)) != row:
                    invalid("índice duplicado o inalcanzable")
            for row in range(rows):
                found = table.match_row(column, table.cell(row, column))
                if found < 0 or found > row:
                    invalid("índice incompleto o no conserva la primera fila")
        tables.append(table)
    return tables
