"""Compilación de bloques de consumo e inspección con saltos planos."""

from dataclasses import dataclass, field

from .context import CONTEXT_IMM, CONTEXT_NONE, CONTEXT_TABLE
from .definitions import DefinitionTable, valid_name
from .errors import FlatLangError
from .program import OP_ELSE, OP_END, OP_IF, OP_IF_IMM, OP_JUMP, Instruction, Program
from .tables import TableCatalog
from .widths import immediate_width


BLOCK_SLOT = 0
BLOCK_JUMP = 1


@dataclass(slots=True)
class ConditionalFrame:
    line_number: int
    context_kind: int
    table_id: int
    pending_test: int
    block_kind: int
    end_jumps: list[int] = field(default_factory=list)
    has_else: bool = False


class ConditionCompiler:
    def __init__(
        self, program: Program, tables: TableCatalog, definitions: DefinitionTable
    ) -> None:
        self.program = program
        self.tables = tables
        self.definitions = definitions
        self.frames: list[ConditionalFrame] = []

    def _test(self, tokens: list[str], line_number: int) -> Instruction:
        if len(tokens) >= 2 and tokens[1] == "IMM":
            if len(tokens) != 3:
                raise FlatLangError(f"se esperaba {tokens[0]} IMM ancho")
            width = immediate_width(tokens[2], self.definitions, line_number)
            return Instruction(OP_IF_IMM, width, line_number=line_number)
        reference = tokens[1] if len(tokens) == 2 else ""
        name, _, column = reference.removeprefix("$").partition(".")
        if not reference.startswith("$") or not valid_name(name) or not valid_name(column):
            raise FlatLangError(f"se esperaba {tokens[0]} $tabla.columna")
        table_id = self.tables.index_of(name)
        if table_id < 0:
            raise FlatLangError(f"tabla no definida: {name}")
        column_id = self.tables.tables[table_id].column_index(column)
        return Instruction(OP_IF, table_id, column_id, line_number=line_number)

    def consume(self, tokens: list[str], line_number: int) -> None:
        keyword = tokens[0]
        code = self.program.instructions
        jump_block = keyword in ("JUMPIF", "JUMPELIF", "JUMPELSE", "JUMPEND")
        block_kind = BLOCK_JUMP if jump_block else BLOCK_SLOT
        opening = "JUMPIF" if jump_block else "IFSLOT"
        ending = "JUMPEND" if jump_block else "ENDIFSLOT"
        if keyword in ("IFSLOT", "JUMPIF"):
            test = self._test(tokens, line_number)
            test.consume = not jump_block
            kind = CONTEXT_IMM if test.kind == OP_IF_IMM else CONTEXT_TABLE
            table_id = test.argument if kind == CONTEXT_TABLE else -1
            self.frames.append(
                ConditionalFrame(line_number, kind, table_id, len(code), block_kind)
            )
            code.append(test)
        elif not self.frames:
            raise FlatLangError(f"{keyword} sin {opening}")
        elif self.frames[-1].block_kind != block_kind:
            raise FlatLangError(f"{keyword} requiere un bloque {opening}")
        elif keyword in ("ELSESLOT", "ENDIFSLOT", "JUMPELSE", "JUMPEND") and len(tokens) != 1:
            raise FlatLangError(f"{keyword} no recibe argumentos")
        elif keyword == ending:
            frame = self.frames.pop()
            end = len(code)
            code.append(Instruction(OP_END, line_number=line_number))
            if frame.pending_test >= 0:
                code[frame.pending_test].target = end + 1
            for jump in frame.end_jumps:
                code[jump].target = end
        elif self.frames[-1].has_else:
            else_name = "JUMPELSE" if jump_block else "ELSESLOT"
            raise FlatLangError(f"{keyword} después de {else_name}")
        elif keyword in ("ELIFSLOT", "ELSESLOT", "JUMPELIF", "JUMPELSE"):
            frame = self.frames[-1]
            frame.end_jumps.append(len(code))
            code.append(Instruction(OP_JUMP, line_number=line_number))
            code[frame.pending_test].target = len(code)
            if keyword in ("ELIFSLOT", "JUMPELIF"):
                test = self._test(tokens, line_number)
                test.consume = not jump_block
                frame.pending_test = len(code)
                frame.context_kind = CONTEXT_IMM if test.kind == OP_IF_IMM else CONTEXT_TABLE
                frame.table_id = test.argument if frame.context_kind == CONTEXT_TABLE else -1
                code.append(test)
            else:
                frame.pending_test = -1
                frame.context_kind = CONTEXT_NONE
                frame.table_id = -1
                frame.has_else = True
                code.append(Instruction(OP_ELSE, line_number=line_number, consume=not jump_block))

    def finish(self) -> Program:
        if self.frames:
            frame = self.frames[-1]
            ending = "JUMPEND" if frame.block_kind == BLOCK_JUMP else "ENDIFSLOT"
            raise FlatLangError(f"línea {frame.line_number}: falta {ending}")
        return self.program
