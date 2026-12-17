"""Operaciones de una regla que dependen de los operandos de CODE."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer, append_literal
from .definitions import valid_name
from .errors import FlatLangError
from .tables import Table, TableCatalog


@dataclass(slots=True)
class Slot:
    choices: dict[str, BitBuffer]


@dataclass(slots=True)
class Put:
    column: int
    name: str
    line_number: int


@dataclass(slots=True)
class Branch:
    table: Table | None
    column: int = 0
    body: list[Operation] = field(default_factory=list)


@dataclass(slots=True)
class IfSlot:
    line_number: int
    branches: list[Branch]


Operation = BitBuffer | Slot | Put | IfSlot
DIRECTIVES = {"SLOT", "IFSLOT", "ELIFSLOT", "ELSESLOT", "ENDIFSLOT", "PUT"}


def _table_branch(tokens: list[str], tables: TableCatalog) -> Branch:
    reference = tokens[1] if len(tokens) == 2 else ""
    name, _, column = reference.removeprefix("$").partition(".")
    if not reference.startswith("$") or not valid_name(name) or not valid_name(column):
        raise FlatLangError(f"se esperaba {tokens[0]} $tabla.columna")
    table = tables.find(name)
    if table is None:
        raise FlatLangError(f"tabla no definida: {name}")
    return Branch(table, table.column_index(column))


class SlotParser:
    """Resuelve columnas y puntos una vez, al cerrar ORCH."""

    def __init__(
        self, prefix: BitBuffer, tables: TableCatalog, points: dict[str, BitBuffer]
    ) -> None:
        self.tables = tables
        self.points = points
        self.program: list[Operation] = [prefix]
        self._stack: list[IfSlot] = []

    @property
    def body(self) -> list[Operation]:
        if self._stack:
            return self._stack[-1].branches[-1].body
        return self.program

    def emitter_output(self) -> BitBuffer:
        # Agrupar emisores consecutivos sin moverlos a través de un SLOT o un PUT.
        body = self.body
        if body and isinstance(body[-1], BitBuffer):
            return body[-1]
        pattern = BitBuffer()
        body.append(pattern)
        return pattern

    def consume(self, line: str, line_number: int) -> None:
        tokens = line.split()
        keyword = tokens[0]
        if keyword == "SLOT":
            choices = {}
            for item in line[len("SLOT"):].split(","):
                name = item.strip()
                if not valid_name(name):
                    raise FlatLangError("se esperaba SLOT nombre[, nombre...]")
                if name not in self.points:
                    raise FlatLangError(f"SLOT referencia un punto no definido: {name}")
                choices[name] = self.points[name]
            self.body.append(Slot(choices))
        elif keyword == "IFSLOT":
            block = IfSlot(line_number, [_table_branch(tokens, self.tables)])
            self.body.append(block)
            self._stack.append(block)
        elif keyword == "PUT":
            if len(tokens) != 2 or not tokens[1].startswith("?") or not valid_name(tokens[1][1:]):
                raise FlatLangError("se esperaba PUT ?columna")
            table = self._stack[-1].branches[-1].table if self._stack else None
            if table is None:
                raise FlatLangError("PUT requiere una fila de IFSLOT o ELIFSLOT")
            name = tokens[1][1:]
            self.body.append(Put(table.column_index(name), name, line_number))
        elif not self._stack:
            raise FlatLangError(f"{keyword} sin IFSLOT")
        elif keyword in ("ELSESLOT", "ENDIFSLOT") and len(tokens) != 1:
            raise FlatLangError(f"{keyword} no recibe argumentos")
        elif keyword == "ENDIFSLOT":
            self._stack.pop()
        elif self._stack[-1].branches[-1].table is None:
            raise FlatLangError(f"{keyword} después de ELSESLOT")
        elif keyword == "ELIFSLOT":
            self._stack[-1].branches.append(_table_branch(tokens, self.tables))
        elif keyword == "ELSESLOT":
            self._stack[-1].branches.append(Branch(None))

    def finish(self) -> list[Operation]:
        if self._stack:
            raise FlatLangError(f"línea {self._stack[-1].line_number}: falta ENDIFSLOT")
        return self.program


def emit_body(
    body: list[Operation],
    tokens: list[str],
    output: BitBuffer,
    position: int = 1,
    row: tuple[str, ...] | None = None,
) -> int:
    """Devuelve la posición del primer operando pendiente en esta línea de CODE."""
    for op in body:
        if isinstance(op, BitBuffer):
            output.append_pattern(op)
        elif isinstance(op, Put):
            # El parser solo admite PUT en una rama con fila.
            assert row is not None
            value = row[op.column]
            if valid_name(value):
                raise FlatLangError(
                    f"ORCH, línea {op.line_number}: PUT ?{op.name} requiere bits o hexadecimal, "
                    f"recibió {value}"
                )
            append_literal(output, value, op.line_number)
        elif position >= len(tokens):
            raise FlatLangError(f"falta el slot {position} de {tokens[0]}")
        elif isinstance(op, Slot):
            operand = tokens[position]
            if operand not in op.choices:
                raise FlatLangError(
                    f"slot {position} de {tokens[0]} esperaba uno de "
                    f"[{', '.join(op.choices)}], recibió {operand}"
                )
            output.append_pattern(op.choices[operand])
            position += 1
        else:
            for branch in op.branches:
                match = None
                if branch.table is not None:
                    match = branch.table.first_match(branch.column, tokens[position])
                    if match is None:
                        continue
                # Solo la rama elegida consume el operando. ELSESLOT no tiene fila.
                position = emit_body(branch.body, tokens, output, position + 1, match)
                break
    return position
