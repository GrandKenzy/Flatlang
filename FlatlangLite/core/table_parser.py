"""Parser de tablas de ORCH, separado de sus registros de almacenamiento."""

from .definitions import valid_name
from .errors import FlatLangError
from .index import StringIndex
from .tables import Table, TableCatalog, valid_cell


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
            names = StringIndex()
            for column in range(len(cells)):
                if names.find(cells[column]) >= 0:
                    raise FlatLangError(f"línea {line_number}: nombres de columna repetidos")
                names.insert(cells[column], column)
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
