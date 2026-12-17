"""Compara carga y búsquedas de tablas Python frente a SQLite :memory:."""

from __future__ import annotations

import argparse
from pathlib import Path
import statistics
from time import perf_counter
from typing import Callable

from core.table_backends import InMemoryTableStore, SQLiteMemoryTableStore, TableStore
from core.tables import Table, TableCatalog
from main import link_project


BackendFactory = Callable[[], TableStore]
BACKENDS: tuple[tuple[str, BackendFactory], ...] = (
    ("Python", InMemoryTableStore),
    ("SQLite :memory:", SQLiteMemoryTableStore),
)


def synthetic_catalog(row_count: int, table_count: int = 1) -> TableCatalog:
    width = max(1, (row_count - 1).bit_length())
    tables = [
        Table(
            f"Synthetic{table_index:03d}",
            ("key", "bits"),
            [
                (f"key_{index:08d}", format(index, f"0{width}b"))
                for index in range(row_count)
            ],
        )
        for table_index in range(table_count)
    ]
    return TableCatalog(tables)


def query_set(tables: list[Table], count: int) -> list[tuple[str, str, str]]:
    queries: list[tuple[str, str, str]] = []
    for table in tables:
        if not table.rows:
            continue
        column = table.columns[0]
        for query_index in range(count):
            row = table.rows[(query_index * 7919) % len(table.rows)]
            queries.append((table.name, column, row[0]))
    return queries


def assert_backend_parity(tables: list[Table], queries: list[tuple[str, str, str]]) -> None:
    stores: list[TableStore] = [InMemoryTableStore(), SQLiteMemoryTableStore()]
    try:
        for store in stores:
            store.load(tables)
        for table_name, column, value in queries:
            expected = stores[0].select_equals(table_name, column, value)
            actual = stores[1].select_equals(table_name, column, value)
            if actual != expected:
                raise RuntimeError(f"backends disagree for {table_name}.{column}={value}")
    finally:
        for store in stores:
            store.close()


def benchmark_backend(
    factory: BackendFactory,
    tables: list[Table],
    queries: list[tuple[str, str, str]],
    runs: int,
) -> tuple[float, float]:
    load_samples: list[float] = []
    search_samples: list[float] = []
    for run_index in range(runs + 1):
        started = perf_counter()
        store = factory()
        store.load(tables)
        load_seconds = perf_counter() - started

        started = perf_counter()
        for table_name, column, value in queries:
            store.select_equals(table_name, column, value)
        search_seconds = perf_counter() - started
        store.close()

        # La primera vuelta calienta código, cachés y asignaciones del intérprete.
        if run_index:
            load_samples.append(load_seconds)
            search_samples.append(search_seconds / len(queries))

    return statistics.median(load_samples), statistics.median(search_samples)


def sample_catalog() -> TableCatalog:
    compilation, _ = link_project(Path(__file__).resolve().parent / "example" / "linker")
    return compilation.tables


def report_case(label: str, catalog: TableCatalog, runs: int, lookups: int) -> None:
    tables = catalog.tables
    queries = query_set(tables, lookups)
    if not queries:
        raise RuntimeError(f"el conjunto {label} no tiene filas para consultar")
    assert_backend_parity(tables, queries)

    row_count = sum(len(table.rows) for table in tables)
    print(f"\n{label}: {row_count} filas, {len(queries)} consultas")
    print("backend             carga ms    búsqueda ms/consulta")
    for backend_name, factory in BACKENDS:
        load_seconds, search_seconds = benchmark_backend(factory, tables, queries, runs)
        print(f"{backend_name:<19} {load_seconds * 1000:>9.3f} {search_seconds * 1000:>21.4f}")


def positive_integer(value: str) -> int:
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("debe ser mayor que cero")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=positive_integer, default=5, help="repeticiones medidas por backend")
    parser.add_argument("--lookups", type=positive_integer, default=25, help="búsquedas por repetición")
    args = parser.parse_args()

    print("La carga incluye crear el backend y cargar filas; se informa la mediana.")
    report_case("fuentes enlazadas", sample_catalog(), args.runs, args.lookups)
    for row_count in (100, 1_000, 10_000, 100_000):
        report_case(f"sintético {row_count}", synthetic_catalog(row_count), args.runs, args.lookups)
    report_case("10 tablas x 10 000", synthetic_catalog(10_000, 10), args.runs, args.lookups)
    report_case("100 tablas x 1 000", synthetic_catalog(1_000, 100), args.runs, args.lookups)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
