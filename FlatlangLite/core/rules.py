"""Reglas del orquestador y catálogo de tablas."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer
from .errors import FlatLangError
from .program import Program
from .source import SourceLine


@dataclass(slots=True)
class Rule:
    """El programa empieza con el prefijo fijo de bits y conserva el orden de ORCH."""

    name: str
    bits: BitBuffer
    line_number: int = 0
    program: Program = field(default_factory=Program)
    source: list[SourceLine] = field(default_factory=list, repr=False)

    @property
    def slots(self) -> list[tuple[str, ...]]:
        """Alternativas de los SLOT explícitos fuera de los condicionales."""
        result = []
        for spec in self.program.slots:
            if spec.depth == 0:
                result.append(tuple(
                    self.program.choices[index].name
                    for index in range(spec.first, spec.first + spec.count)
                ))
        return result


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
    """Bloque con prefijo fijo y programa ejecutable, referenciado por su índice."""

    name: str
    bits: BitBuffer
    line_number: int = 0
    program: Program = field(default_factory=Program)
    source: list[SourceLine] = field(default_factory=list, repr=False)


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
