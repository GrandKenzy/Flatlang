"""Contextos de slots y marcos de continuación, con campos explícitos."""

from dataclasses import dataclass, field

from .bits import BitBuffer


CONTEXT_NONE = 0
CONTEXT_TABLE = 1
CONTEXT_IMM = 2


@dataclass(slots=True)
class SlotContext:
    kind: int = CONTEXT_NONE
    table_id: int = -1
    row_id: int = -1
    value: BitBuffer = field(default_factory=BitBuffer)


@dataclass(slots=True)
class SlotFrame:
    program_id: int
    resume_pc: int
    context_depth: int
    context: SlotContext
