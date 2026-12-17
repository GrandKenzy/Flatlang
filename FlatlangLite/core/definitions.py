"""Tabla de etiquetas; una lista explícita facilita su traslado a C."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer
from .errors import FlatLangError


@dataclass(slots=True)
class Definition:
    name: str
    bits: BitBuffer


def valid_name(name: str) -> bool:
    if not name or not (name[0].isascii() and (name[0].isalpha() or name[0] == "_")):
        return False
    return all(char.isascii() and (char.isalnum() or char == "_") for char in name[1:])


@dataclass(slots=True)
class DefinitionTable:
    entries: list[Definition] = field(default_factory=list)

    def find(self, name: str) -> Definition | None:
        for definition in self.entries:
            if definition.name == name:
                return definition
        return None

    def add(self, name: str, bits: BitBuffer, line_number: int) -> None:
        if self.find(name) is not None:
            raise FlatLangError(f"línea {line_number}: definición repetida: {name}")
        self.entries.append(Definition(name, bits))
