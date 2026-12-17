"""Lectura de ORCH y resolución de reglas, puntos y tablas."""

from .bits import BitBuffer
from .data import DataTable
from .definitions import DefinitionTable, valid_name
from .emitters import EmitterTable, emit_instruction
from .errors import FlatLangError
from .index import StringIndex
from .program import Program
from .rules import Point, PointCatalog, Rule, RuleCatalog
from .slots import DIRECTIVES, SlotParser
from .source import SourceLine
from .table_parser import TableParser
from .memory_loader import load_memory
from .tables import TableCatalog


class OrchestratorParser:
    """Lee tablas, puntos y reglas con los slots que cada una exige."""

    def __init__(
        self,
        definitions: DefinitionTable,
        emitters: EmitterTable,
        data: DataTable,
        base_dir=None,
        dependencies=None,
    ) -> None:
        self.definitions = definitions
        self.emitters = emitters
        self.data = data
        self.base_dir = base_dir if base_dir is not None else "."
        self.dependencies = dependencies
        self.tables = TableParser()
        self.rules = RuleCatalog()
        self.points = PointCatalog()
        self._current_rule = -1
        self._current_point = -1

    def consume(self, line: str, line_number: int) -> None:
        if self.tables.in_table:
            self.tables.consume(line, line_number)
            return

        if line.split(maxsplit=1)[0] == "LMEM":
            self._current_rule = self._current_point = -1
            load_memory(line[len("LMEM"):], self.tables.catalog, line_number,
                        self.base_dir, self.dependencies)
            return

        if line.startswith("@TABLE"):
            self._current_rule = -1
            self._current_point = -1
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
                self._current_point = -1
                self._current_rule = len(self.rules.entries) - 1
            else:
                self._current_rule = -1
                self.points.add(Point(name, BitBuffer(), line_number), line_number)
                self._current_point = len(self.points.entries) - 1
            return

        if self._current_rule >= 0:
            self.rules.entries[self._current_rule].source.append(SourceLine(line_number, line))
        elif self._current_point >= 0:
            self.points.entries[self._current_point].source.append(SourceLine(line_number, line))
        elif tokens[0] in DIRECTIVES:
            raise FlatLangError(
                f"línea {line_number}: {tokens[0]} solo se permite dentro de RULE o POINT"
            )
        else:
            self.tables.consume(line, line_number)

    def _compile_body(
        self, name: str, scope: str, prefix: BitBuffer, source: list[SourceLine],
        tables: TableCatalog, point_names: StringIndex,
    ) -> Program:
        parser = SlotParser(prefix, tables, point_names, self.definitions, self.data)
        for source_line in source:
            line_number, line = source_line.line_number, source_line.text
            if line.split(maxsplit=1)[0] in DIRECTIVES:
                try:
                    parser.consume(line, line_number)
                except FlatLangError as exc:
                    raise FlatLangError(f"línea {line_number}, {scope} {name}: {exc}") from exc
            else:
                emit_instruction(
                    line, self.definitions, self.emitters, self.data,
                    parser.emitter_output(), line_number,
                )
        program = parser.finish()
        source.clear()
        return program

    def finish(self) -> tuple[TableCatalog, RuleCatalog, PointCatalog]:
        # Las reglas pueden referirse a puntos y tablas definidos más abajo.
        self._current_rule = -1
        tables = self.tables.finish()
        point_names = StringIndex()
        for point_id in range(len(self.points.entries)):
            point_names.insert(self.points.entries[point_id].name, point_id)
        for point in self.points.entries:
            point.program = self._compile_body(
                point.name, "punto", point.bits, point.source, tables, point_names
            )
        for rule in self.rules.entries:
            rule.program = self._compile_body(
                rule.name, "regla", rule.bits, rule.source, tables, point_names
            )
        return tables, self.rules, self.points
