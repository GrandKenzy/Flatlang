"""Almacenamientos intercambiables para medir tablas temporales."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Iterable, Protocol

from .errors import FlatLangError
from .index import StringIndex
from .tables import Table, TableCatalog


class TableStore(Protocol):
    def load(self, tables: Iterable[Table]) -> None: ...

    def select_equals(self, table_name: str, column: str, value: str) -> list[tuple[str, ...]]: ...

    def close(self) -> None: ...


class InMemoryTableStore:
    """Tablas representadas por listas de filas y búsqueda lineal por columna."""

    def __init__(self) -> None:
        self._catalog = TableCatalog()

    def load(self, tables: Iterable[Table]) -> None:
        tables_copy = []
        for table in tables:
            tables_copy.append(Table(
                table.name,
                table.columns,
                [tuple(cell for cell in row) for row in table.rows],
            ))
        self._catalog = TableCatalog(tables_copy)

    def select_equals(self, table_name: str, column: str, value: str) -> list[tuple[str, ...]]:
        return self._catalog.select_equals(table_name, column, value)

    def close(self) -> None:
        self._catalog = TableCatalog()


@dataclass(slots=True)
class SQLiteTable:
    sql_name: str
    table: Table


class SQLiteMemoryTableStore:
    """SQLite efímero; usa identificadores internos y parámetros para los valores."""

    def __init__(self) -> None:
        self._connection = sqlite3.connect(":memory:")
        self._tables: list[SQLiteTable] = []
        self._names = StringIndex()

    def load(self, tables: Iterable[Table]) -> None:
        for table in tables:
            sql_table = f"t{len(self._tables)}"
            sql_columns = tuple(f"c{column_index}" for column_index in range(len(table.columns)))
            declaration = ", ".join(f'"{column}" TEXT NOT NULL' for column in sql_columns)
            self._connection.execute(f'CREATE TABLE "{sql_table}" ({declaration})')
            placeholders = ", ".join("?" for _ in sql_columns)
            self._connection.executemany(
                f'INSERT INTO "{sql_table}" VALUES ({placeholders})', table.rows
            )
            self._names.insert(table.name, len(self._tables))
            self._tables.append(SQLiteTable(sql_table, table))
        self._connection.commit()

    def select_equals(self, table_name: str, column: str, value: str) -> list[tuple[str, ...]]:
        table_id = self._names.find(table_name)
        if table_id < 0:
            raise FlatLangError(f"tabla no definida: {table_name}")
        stored = self._tables[table_id]
        sql_table, table = stored.sql_name, stored.table
        column_index = table.column_index(column)
        select_columns = ", ".join(f'"c{index}"' for index in range(len(table.columns)))
        query = (
            f'SELECT {select_columns} FROM "{sql_table}" '
            f'WHERE "c{column_index}" = ? ORDER BY rowid'
        )
        return [tuple(row) for row in self._connection.execute(query, (value,)).fetchall()]

    def close(self) -> None:
        self._connection.close()
        self._tables.clear()
        self._names = StringIndex()
