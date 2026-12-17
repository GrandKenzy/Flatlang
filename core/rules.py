"""Reglas del orquestador y catálogo de tablas."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer
from .data import DataTable
from .definitions import DefinitionTable, valid_name
from .emitters import EmitterTable, emit_instruction
from .errors import FlatLangError
from .slots import DIRECTIVES, Operation, Slot, SlotParser
from .tables import TableCatalog, TableParser


@dataclass(slots=True)
class Rule:
    """El programa empieza con el prefijo fijo de bits y conserva el orden de ORCH."""

    name: str
    bits: BitBuffer
    line_number: int = 0
    program: list[Operation] = field(default_factory=list)

    @property
    def slots(self) -> list[tuple[str, ...]]:
        """Alternativas de los SLOT explícitos fuera de los condicionales."""
        return [tuple(op.choices) for op in self.program if isinstance(op, Slot)]


@dataclass(slots=True)
class RuleCatalog:
    entries: list[Rule] = field(default_factory=list)

    def find(self, name: str) -> Rule | None:
        for rule in self.entries:
            if rule.name == name:
                return rule
        return None

    def add(self, rule: Rule, line_number: int) -> None:
        if self.find(rule.name) is not None:
            raise FlatLangError(f"línea {line_number}: regla repetida: {rule.name}")
        self.entries.append(rule)


@dataclass(slots=True)
class Point:
    name: str
    bits: BitBuffer


@dataclass(slots=True)
class PointCatalog:
    entries: list[Point] = field(default_factory=list)

    def find(self, name: str) -> Point | None:
        for point in self.entries:
            if point.name == name:
                return point
        return None

    def add(self, point: Point, line_number: int) -> None:
        if self.find(point.name) is not None:
            raise FlatLangError(f"línea {line_number}: punto repetido: {point.name}")
        self.entries.append(point)


class OrchestratorParser:
    """Lee tablas, puntos y reglas con los slots que cada una exige."""

    def __init__(
        self,
        definitions: DefinitionTable,
        emitters: EmitterTable,
        data: DataTable,
    ) -> None:
        self.definitions = definitions
        self.emitters = emitters
        self.data = data
        self.tables = TableParser()
        self.rules = RuleCatalog()
        self.points = PointCatalog()
        self._bodies: dict[str, list[tuple[int, str]]] = {}
        self._current_rule: list[tuple[int, str]] | None = None
        self._current_point: Point | None = None

    def consume(self, line: str, line_number: int) -> None:
        if self.tables.in_table:
            self.tables.consume(line, line_number)
            return

        if line.startswith("@TABLE"):
            self._current_rule = None
            self._current_point = None
            self.tables.consume(line, line_number)
            return

        tokens = line.split()
        if tokens[0] in ("RULE", "POINT"):
            if (
                len(tokens) != 2
                or not tokens[1].endswith(":")
                or not valid_name(tokens[1][:-1])
            ):
                raise FlatLangError(f"línea {line_number}: se esperaba RULE nombre: o POINT nombre:")
            name = tokens[1][:-1]
            if tokens[0] == "RULE":
                self.rules.add(Rule(name, BitBuffer(), line_number), line_number)
                self._current_point = None
                self._current_rule = []
                self._bodies[name] = self._current_rule
            else:
                self._current_rule = None
                self._current_point = Point(name, BitBuffer())
                self.points.add(self._current_point, line_number)
            return

        if self._current_rule is not None:
            self._current_rule.append((line_number, line))
        elif tokens[0] in DIRECTIVES:
            raise FlatLangError(f"línea {line_number}: {tokens[0]} solo se permite dentro de RULE")
        elif self._current_point is None:
            self.tables.consume(line, line_number)
        else:
            emit_instruction(
                line, self.definitions, self.emitters, self.data, self._current_point.bits, line_number
            )

    def finish(self) -> tuple[TableCatalog, RuleCatalog, PointCatalog]:
        # Las reglas pueden referirse a puntos y tablas definidos más abajo.
        self._current_rule = None
        tables = self.tables.finish()
        points = {point.name: point.bits for point in self.points.entries}
        for rule in self.rules.entries:
            parser = SlotParser(rule.bits, tables, points)
            for line_number, line in self._bodies.pop(rule.name):
                if line.split(maxsplit=1)[0] in DIRECTIVES:
                    try:
                        parser.consume(line, line_number)
                    except FlatLangError as exc:
                        raise FlatLangError(f"línea {line_number}, regla {rule.name}: {exc}") from exc
                else:
                    emit_instruction(
                        line, self.definitions, self.emitters, self.data,
                        parser.emitter_output(), line_number,
                    )
            rule.program = parser.finish()
        return tables, self.rules, self.points
