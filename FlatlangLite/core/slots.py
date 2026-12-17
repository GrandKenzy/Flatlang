"""Compila SLOT y los condicionales a operaciones planas con saltos."""

from .bits import BitBuffer
from .byteorder import ORDER_BE, ORDER_LE, ORDER_RAW
from .conditions import ConditionCompiler
from .context import CONTEXT_IMM, CONTEXT_NONE, CONTEXT_TABLE
from .data import DataTable
from .definitions import DefinitionTable, valid_name
from .errors import FlatLangError
from .index import StringIndex
from .messages import parse_error_message
from .operands import resolve_bits
from .program import (
    OP_BITS, OP_FERROR, OP_PUT, OP_PUT_IMM, OP_SLOT, OP_POINT_JUMP, OP_REPLACE,
    SOURCE_IMM, SOURCE_PATTERN, SOURCE_TABLE,
    Instruction, Program, ReplaceSpec, SlotChoice, SlotSpec,
)
from .replacement import parse_offset
from .tables import TableCatalog
from .widths import width_of


DIRECTIVES = (
    "SLOT", "IFSLOT", "ELIFSLOT", "ELSESLOT", "ENDIFSLOT", "PUT", "REPLACE",
    "JUMP", "JUMPIF", "JUMPELIF", "JUMPELSE", "JUMPEND", "FERROR",
)


class SlotParser:
    def __init__(
        self, prefix: BitBuffer, tables: TableCatalog, point_names: StringIndex,
        definitions: DefinitionTable, data: DataTable,
    ) -> None:
        self.tables = tables
        self.point_names = point_names
        self.definitions = definitions
        self.data = data
        self.program = Program(
            instructions=[Instruction(OP_BITS, 0)], patterns=[prefix]
        )
        self.conditions = ConditionCompiler(self.program, tables, definitions)

    def emitter_output(self) -> BitBuffer:
        code = self.program.instructions
        if code and code[-1].kind == OP_BITS:
            return self.program.patterns[code[-1].argument]
        pattern = BitBuffer()
        code.append(Instruction(OP_BITS, len(self.program.patterns)))
        self.program.patterns.append(pattern)
        return pattern

    def _field(self, operand: str, operation: str) -> tuple[int, int]:
        if not operand.startswith("?") or not valid_name(operand[1:]):
            raise FlatLangError(f"{operation} requiere un campo ?nombre")
        frame = self.conditions.frames[-1] if self.conditions.frames else None
        if frame is None or frame.context_kind == CONTEXT_NONE:
            raise FlatLangError(f"{operation} requiere un contexto de condición")
        name = operand[1:]
        if frame.context_kind == CONTEXT_IMM:
            if name != "value":
                raise FlatLangError("el contexto IMM solo expone ?value")
            return CONTEXT_IMM, -1
        return CONTEXT_TABLE, self.tables.tables[frame.table_id].column_index(name)

    def _put(self, tokens: list[str], line_number: int) -> None:
        if len(tokens) not in (2, 3) or not tokens[1].startswith("?") or not valid_name(tokens[1][1:]):
            raise FlatLangError("se esperaba PUT ?campo [LE|BE]")
        order = ORDER_RAW
        if len(tokens) == 3:
            if tokens[2] == "LE":
                order = ORDER_LE
            elif tokens[2] == "BE":
                order = ORDER_BE
            else:
                raise FlatLangError("PUT solo admite LE o BE como orden de bytes")
        kind, column = self._field(tokens[1], "PUT")
        name = tokens[1][1:]
        if kind == CONTEXT_IMM:
            op = Instruction(OP_PUT_IMM, line_number=line_number, name=name, order=order)
        else:
            op = Instruction(OP_PUT, column, line_number=line_number, name=name, order=order)
        self.program.instructions.append(op)

    def _replace(self, tokens: list[str], line_number: int) -> None:
        if len(tokens) != 4:
            raise FlatLangError("se esperaba REPLACE ancho offset dato")
        width = width_of(tokens[1], self.definitions, line_number)
        offset = parse_offset(tokens[2])
        operand = tokens[3]
        if operand.startswith("?"):
            kind, source_id = self._field(operand, "REPLACE")
            source_kind = SOURCE_IMM if kind == CONTEXT_IMM else SOURCE_TABLE
            name = operand[1:]
        else:
            pattern = resolve_bits(operand, self.definitions, self.data, line_number)
            if pattern.bit_length != width:
                raise FlatLangError(
                    f"REPLACE espera {width} bits; recibió {pattern.bit_length}"
                )
            source_kind = SOURCE_PATTERN
            source_id = len(self.program.patterns)
            self.program.patterns.append(pattern)
            name = operand
        replace_id = len(self.program.replacements)
        self.program.replacements.append(ReplaceSpec(width, offset, source_kind, source_id, name))
        self.program.instructions.append(
            Instruction(OP_REPLACE, replace_id, line_number=line_number)
        )

    def _slot(self, line: str, line_number: int) -> None:
        first = len(self.program.choices)
        for item in line[len("SLOT"):].split(","):
            name = item.strip()
            if not valid_name(name):
                raise FlatLangError("se esperaba SLOT nombre[, nombre...]")
            point_id = self.point_names.find(name)
            if point_id < 0:
                raise FlatLangError(f"SLOT referencia un punto no definido: {name}")
            repeated = False
            for index in range(first, len(self.program.choices)):
                if self.program.choices[index].point_id == point_id:
                    repeated = True
                    break
            if not repeated:
                self.program.choices.append(SlotChoice(name, point_id))
        slot_id = len(self.program.slots)
        self.program.slots.append(
            SlotSpec(first, len(self.program.choices) - first, len(self.conditions.frames))
        )
        self.program.instructions.append(
            Instruction(OP_SLOT, slot_id, line_number=line_number)
        )

    def _point_jump(self, tokens: list[str], line_number: int) -> None:
        if len(tokens) != 2 or not valid_name(tokens[1]):
            raise FlatLangError("se esperaba JUMP nombre_de_POINT")
        point_id = self.point_names.find(tokens[1])
        if point_id < 0:
            raise FlatLangError(f"punto no definido: {tokens[1]}")
        self.program.instructions.append(
            Instruction(OP_POINT_JUMP, point_id, line_number=line_number, name=tokens[1])
        )

    def consume(self, line: str, line_number: int) -> None:
        tokens = line.split()
        keyword = tokens[0]
        if keyword == "SLOT":
            self._slot(line, line_number)
        elif keyword == "PUT":
            self._put(tokens, line_number)
        elif keyword == "REPLACE":
            self._replace(tokens, line_number)
        elif keyword == "JUMP":
            self._point_jump(tokens, line_number)
        elif keyword == "FERROR":
            message = parse_error_message(line)
            message_id = len(self.program.messages)
            self.program.messages.append(message)
            self.program.instructions.append(
                Instruction(OP_FERROR, message_id, line_number=line_number)
            )
        else:
            self.conditions.consume(tokens, line_number)

    def finish(self) -> Program:
        return self.conditions.finish()
