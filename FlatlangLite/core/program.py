"""Registros de operaciones y arrays de datos trasladables a structs de C."""

from dataclasses import dataclass, field

from .bits import BitBuffer
from .byteorder import ORDER_RAW


OP_BITS = 1
OP_SLOT = 2
OP_IF = 3
OP_ELSE = 4
OP_END = 5
OP_JUMP = 6
OP_PUT = 7
OP_IF_IMM = 8
OP_PUT_IMM = 9
OP_REPLACE = 10
OP_POINT_JUMP = 11
OP_FERROR = 12

SOURCE_PATTERN = 0
SOURCE_TABLE = 1
SOURCE_IMM = 2


@dataclass(slots=True)
class Instruction:
    kind: int
    argument: int = -1
    column: int = -1
    target: int = -1
    line_number: int = 0
    name: str = ""
    order: int = ORDER_RAW
    consume: bool = True


@dataclass(slots=True)
class SlotChoice:
    name: str
    point_id: int


@dataclass(slots=True)
class SlotSpec:
    first: int
    count: int
    depth: int


@dataclass(slots=True)
class ReplaceSpec:
    width_bits: int
    offset: int
    source_kind: int
    source_id: int
    name: str = ""


@dataclass(slots=True)
class Program:
    instructions: list[Instruction] = field(default_factory=list)
    patterns: list[BitBuffer] = field(default_factory=list)
    choices: list[SlotChoice] = field(default_factory=list)
    slots: list[SlotSpec] = field(default_factory=list)
    replacements: list[ReplaceSpec] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
