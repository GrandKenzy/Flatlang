"""Tablas temporales declaradas en ORCH."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer, append_literal, valid_literal
from .definitions import valid_name
from .errors import FlatLangError
from .index import StringIndex


def valid_cell(value: str) -> bool:
    return valid_name(value) or valid_literal(value)


@dataclass(slots=True)
class Table:
    name: str
    columns: tuple[str, ...]
    rows: list[tuple[str, ...]] = field(default_factory=list)
    _indexes: list[StringIndex] = field(
        default_factory=list, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        self._indexes = [StringIndex() for _ in self.columns]

    def column_index(self, column: str) -> int:
        try:
            return self.columns.index(column)
        except ValueError as exc:
            raise FlatLangError(f"columna no definida en {self.name}: {column}") from exc

    def match_row(self, column: int, value: str) -> int:
        """Indexa la columna al primer uso y devuelve el ID de su primera fila."""
        index = self._indexes[column]
        if not index.values:
            for row_id in range(len(self.rows)):
                index.insert(self.rows[row_id][column], row_id)
        return index.find(value)

    def first_match(self, column: int, value: str) -> tuple[str, ...] | None:
        row_id = self.match_row(column, value)
        return self.rows[row_id] if row_id >= 0 else None

    def pattern(self, row: int, column: int) -> BitBuffer | None:
        value = self.rows[row][column]
        if not valid_literal(value):
            return None
        pattern = BitBuffer()
        append_literal(pattern, value, 0)
        return pattern


@dataclass(slots=True)
class TableCatalog:
    tables: list[Table] = field(default_factory=list)
    _by_name: StringIndex = field(default_factory=StringIndex, init=False, repr=False)

    def __post_init__(self) -> None:
        for table_id in range(len(self.tables)):
            self._by_name.insert(self.tables[table_id].name, table_id)

    def index_of(self, name: str) -> int:
        return self._by_name.find(name)

    def find(self, name: str) -> Table | None:
        table_id = self.index_of(name)
        return self.tables[table_id] if table_id >= 0 else None

    def add(self, table: Table, line_number: int) -> None:
        if self.index_of(table.name) >= 0:
            raise FlatLangError(f"línea {line_number}: tabla repetida: {table.name}")
        self._by_name.insert(table.name, len(self.tables))
        self.tables.append(table)

    def select_equals(self, table_name: str, column: str, value: str) -> list[tuple[str, ...]]:
        table = self.find(table_name)
        if table is None:
            raise FlatLangError(f"tabla no definida: {table_name}")
        index = table.column_index(column)
        return [row for row in table.rows if row[index] == value]
