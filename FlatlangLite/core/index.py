"""Índice string -> entero con arrays y direccionamiento abierto."""

from dataclasses import dataclass, field


MISSING = -1


def string_hash(key: str) -> int:
    """FNV-1a de 32 bits para los nombres ASCII del lenguaje."""
    value = 2166136261
    for char in key:
        value = ((value ^ ord(char)) * 16777619) & 0xFFFFFFFF
    return value


@dataclass(slots=True)
class StringIndex:
    keys: list[str] = field(default_factory=list)
    values: list[int] = field(default_factory=list)
    count: int = 0

    def find(self, key: str) -> int:
        if not self.values:
            return MISSING
        mask = len(self.values) - 1
        slot = string_hash(key) & mask
        while self.values[slot] != MISSING:
            if self.keys[slot] == key:
                return self.values[slot]
            slot = (slot + 1) & mask
        return MISSING

    def insert(self, key: str, value: int) -> int:
        """Conserva el primer valor para una clave repetida."""
        if value < 0:
            raise ValueError("el índice requiere valores no negativos")
        existing = self.find(key)
        if existing != MISSING:
            return existing
        if (self.count + 1) * 3 >= len(self.values) * 2:
            self._grow()
        self._place(key, value)
        return value

    def _place(self, key: str, value: int) -> None:
        mask = len(self.values) - 1
        slot = string_hash(key) & mask
        while self.values[slot] != MISSING:
            slot = (slot + 1) & mask
        self.keys[slot] = key
        self.values[slot] = value
        self.count += 1

    def _grow(self) -> None:
        old_keys = self.keys
        old_values = self.values
        capacity = max(8, len(old_values) * 2)
        self.keys = [""] * capacity
        self.values = [MISSING] * capacity
        self.count = 0
        for slot in range(len(old_values)):
            if old_values[slot] != MISSING:
                self._place(old_keys[slot], old_values[slot])
