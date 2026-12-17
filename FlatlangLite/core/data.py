"""Reservas de DATA y sus valores iniciales de anchura exacta."""

from __future__ import annotations

from dataclasses import dataclass, field

from .bits import BitBuffer
from .errors import FlatLangError


@dataclass(slots=True)
class DataReservation:
    name: str
    width_bits: int
    initial_bits: BitBuffer
    value_bits: int


@dataclass(slots=True)
class PushRecord:
    name: str
    bit_offset: int
    width_bits: int


@dataclass(slots=True)
class DataTable:
    entries: list[DataReservation] = field(default_factory=list)
    pushes: list[PushRecord] = field(default_factory=list)

    def find(self, name: str) -> DataReservation | None:
        for entry in self.entries:
            if entry.name == name:
                return entry
        return None

    def add(self, entry: DataReservation, line_number: int) -> None:
        if self.find(entry.name) is not None:
            raise FlatLangError(f"línea {line_number}: reserva repetida: {entry.name}")
        self.entries.append(entry)

    def push(self, name: str, output: BitBuffer, line_number: int) -> None:
        entry = self.find(name)
        if entry is None:
            raise FlatLangError(f"línea {line_number}: espacio no definido: {name}")
        self.pushes.append(PushRecord(name, output.bit_length, entry.width_bits))
        output.append_pattern(entry.initial_bits)
