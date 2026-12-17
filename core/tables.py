"""Tablas temporales declaradas en ORCH."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import valid_literal
from .definitions import valid_name
from .errors import FlatLangError


def valid_cell(value: str) -> bool:
    return valid_name(value) or valid_literal(value)


@dataclass(slots=True)
class Table:
    name: str
    columns: tuple[str, ...]
    rows: list[tuple[str, ...]] = field(default_factory=list)
    _indexes: dict[int, dict[str, tuple[str, ...]]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    def column_index(self, column: str) -> int:
        try:
            return self.columns.index(column)
        except ValueError as exc:
            raise FlatLangError(f"columna no definida en {self.name}: {column}") from exc

    def first_match(self, column: int, value: str) -> tuple[str, ...] | None:
        """Indexa al primer uso de IFSLOT y conserva la primera fila en orden de fuente."""
        if column not in self._indexes:
            index = {}
            for row in self.rows:
                index.setdefault(row[column], row)
            self._indexes[column] = index
        return self._indexes[column].get(value)


@dataclass(slots=True)
class TableCatalog:
    tables: list[Table] = field(default_factory=list)
    _by_name: dict[str, Table] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        self._by_name = {table.name: table for table in self.tables}

    def find(self, name: str) -> Table | None:
        return self._by_name.get(name)

    def add(self, table: Table, line_number: int) -> None:
        if table.name in self._by_name:
            raise FlatLangError(f"línea {line_number}: tabla repetida: {table.name}")
        self.tables.append(table)
        self._by_name[table.name] = table

    def select_equals(self, table_name: str, column: str, value: str) -> list[tuple[str, ...]]:
        table = self.find(table_name)
        if table is None:
            raise FlatLangError(f"tabla no definida: {table_name}")
        index = table.column_index(column)
        return [row for row in table.rows if row[index] == value]


class TableParser:
    """Parser incremental de bloques @TABLE, fila semántica, filas y @END."""

    def __init__(self) -> None:
        self.catalog = TableCatalog()
        self._name: str | None = None
        self._start_line = 0
        self._columns: tuple[str, ...] | None = None
        self._rows: list[tuple[str, ...]] = []

    @property
    def in_table(self) -> bool:
        return self._name is not None

    @staticmethod
    def _parse_row(line: str, line_number: int) -> tuple[str, ...]:
        if not line.startswith("|") or not line.endswith("|"):
            raise FlatLangError(f"línea {line_number}: se esperaba una fila delimitada por |")
        cells = tuple(cell.strip() for cell in line[1:-1].split("|"))
        if not cells or any(not cell for cell in cells):
            raise FlatLangError(f"línea {line_number}: las celdas de tabla no pueden estar vacías")
        return cells

    def consume(self, line: str, line_number: int) -> None:
        if self._name is None:
            tokens = line.split()
            if len(tokens) != 2 or tokens[0] != "@TABLE" or not valid_name(tokens[1]):
                raise FlatLangError(f"línea {line_number}: se esperaba @TABLE nombre")
            if self.catalog.find(tokens[1]) is not None:
                raise FlatLangError(f"línea {line_number}: tabla repetida: {tokens[1]}")
            self._name = tokens[1]
            self._start_line = line_number
            self._columns = None
            self._rows = []
            return

        if line == "@END":
            if self._columns is None:
                raise FlatLangError(f"línea {line_number}: falta la fila semántica de {self._name}")
            self.catalog.add(Table(self._name, self._columns, self._rows), self._start_line)
            self._name = None
            self._columns = None
            self._rows = []
            return

        if line.startswith("@"):
            raise FlatLangError(f"línea {line_number}: se esperaba una fila o @END para {self._name}")

        cells = self._parse_row(line, line_number)
        if self._columns is None:
            if any(not valid_name(cell) for cell in cells):
                raise FlatLangError(f"línea {line_number}: encabezado con nombre de columna inválido")
            if len(set(cells)) != len(cells):
                raise FlatLangError(f"línea {line_number}: nombres de columna repetidos")
            self._columns = cells
            return

        if len(cells) != len(self._columns):
            raise FlatLangError(
                f"línea {line_number}: la fila tiene {len(cells)} celdas; "
                f"se esperaban {len(self._columns)}"
            )
        if any(not valid_cell(cell) for cell in cells):
            raise FlatLangError(
                f"línea {line_number}: los datos deben ser bits, hexadecimales o palabras sin comillas"
            )
        self._rows.append(cells)

    def finish(self) -> TableCatalog:
        if self._name is not None:
            raise FlatLangError(f"línea {self._start_line}: falta @END para {self._name}")
        return self.catalog
