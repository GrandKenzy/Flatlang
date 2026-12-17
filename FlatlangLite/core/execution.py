"""Ejecución iterativa de reglas con un contador de programa y una pila de filas."""

from .bits import BitBuffer
from .byteorder import append_ordered
from .context import CONTEXT_IMM, CONTEXT_TABLE, SlotContext, SlotFrame
from .errors import FlatLangError, ForcedError
from .numbers import UnsignedNumber, number_bits, parse_unsigned
from .program import (
    OP_BITS, OP_ELSE, OP_END, OP_FERROR, OP_IF, OP_IF_IMM, OP_JUMP, OP_PUT, OP_PUT_IMM,
    OP_POINT_JUMP, OP_REPLACE, OP_SLOT, SOURCE_IMM, SOURCE_PATTERN, SOURCE_TABLE, Program,
)
from .replacement import replace_bits
from .rules import PointCatalog
from .tables import TableCatalog


def emit_program(
    program: Program,
    tokens: list[str],
    output: BitBuffer,
    tables: TableCatalog,
    points: PointCatalog,
) -> int:
    pc = 0
    root_program = program
    program_id = -1
    instruction_start = output.bit_length
    position = 1
    context = SlotContext()
    contexts: list[SlotContext] = []
    frames: list[SlotFrame] = []
    jump_positions: list[int] = []
    number = UnsignedNumber()
    number_position = -1
    while True:
        if pc >= len(program.instructions):
            if not frames:
                break
            frame = frames.pop()
            program_id = frame.program_id
            program = root_program if program_id < 0 else points.entries[program_id].program
            pc = frame.resume_pc
            context = frame.context
            del contexts[frame.context_depth:]
            continue
        op = program.instructions[pc]
        if op.kind == OP_BITS:
            output.append_pattern(program.patterns[op.argument])
        elif op.kind == OP_FERROR:
            raise ForcedError(program.messages[op.argument], op.line_number)
        elif op.kind == OP_PUT:
            if context.kind != CONTEXT_TABLE:
                raise FlatLangError("PUT sin contexto de fila")
            table = tables.tables[context.table_id]
            pattern = table.pattern(context.row_id, op.argument)
            if pattern is None:
                value = table.rows[context.row_id][op.argument]
                raise FlatLangError(
                    f"ORCH, línea {op.line_number}: PUT ?{op.name} requiere bits o hexadecimal, "
                    f"recibió {value}"
                )
            append_ordered(output, pattern, op.order, op.line_number)
        elif op.kind == OP_PUT_IMM:
            if context.kind != CONTEXT_IMM:
                raise FlatLangError("PUT ?value sin contexto IMM")
            append_ordered(output, context.value, op.order, op.line_number)
        elif op.kind == OP_REPLACE:
            spec = program.replacements[op.argument]
            if spec.source_kind == SOURCE_PATTERN:
                pattern = program.patterns[spec.source_id]
            elif spec.source_kind == SOURCE_IMM:
                if context.kind != CONTEXT_IMM:
                    raise FlatLangError("REPLACE ?value sin contexto IMM")
                pattern = context.value
            elif spec.source_kind == SOURCE_TABLE:
                if context.kind != CONTEXT_TABLE:
                    raise FlatLangError("REPLACE sin contexto de fila")
                table = tables.tables[context.table_id]
                pattern = table.pattern(context.row_id, spec.source_id)
                if pattern is None:
                    value = table.rows[context.row_id][spec.source_id]
                    raise FlatLangError(
                        f"ORCH, línea {op.line_number}: REPLACE ?{spec.name} requiere "
                        f"bits o hexadecimal, recibió {value}"
                    )
            else:
                raise FlatLangError(f"origen de REPLACE desconocido: {spec.source_kind}")
            replace_bits(
                output, instruction_start, spec.width_bits, spec.offset, pattern, op.line_number
            )
        elif op.kind == OP_JUMP:
            pc = op.target
            continue
        elif op.kind == OP_POINT_JUMP:
            if not jump_positions:
                jump_positions = [-1] * len(points.entries)
            if jump_positions[op.argument] == position:
                raise FlatLangError(
                    f"ORCH, línea {op.line_number}: ciclo de JUMP hacia {op.name} "
                    "sin consumir slots"
                )
            jump_positions[op.argument] = position
            program_id = op.argument
            program = points.entries[program_id].program
            pc = 0
            context = SlotContext()
            # El salto abandona también cualquier continuación abierta por SLOT.
            contexts.clear()
            frames.clear()
            continue
        elif op.kind == OP_END:
            context = contexts.pop()
        elif position >= len(tokens):
            raise FlatLangError(f"falta el slot {position} de {tokens[0]}")
        elif op.kind == OP_SLOT:
            spec = program.slots[op.argument]
            matched = -1
            for index in range(spec.first, spec.first + spec.count):
                if program.choices[index].name == tokens[position]:
                    matched = program.choices[index].point_id
                    break
            if matched < 0:
                names = [program.choices[index].name
                         for index in range(spec.first, spec.first + spec.count)]
                raise FlatLangError(
                    f"slot {position} de {tokens[0]} esperaba uno de "
                    f"[{', '.join(names)}], recibió {tokens[position]}"
                )
            position += 1
            point = points.entries[matched]
            if not point.program.instructions or (
                len(point.program.instructions) == 1
                and point.program.instructions[0].kind == OP_BITS
            ):
                output.append_pattern(point.bits)
            else:
                frames.append(SlotFrame(program_id, pc + 1, len(contexts), context))
                program_id = matched
                program = point.program
                pc = 0
                context = SlotContext()
                continue
        elif op.kind == OP_IF:
            match = tables.tables[op.argument].match_row(op.column, tokens[position])
            if match < 0:
                pc = op.target
                continue
            contexts.append(context)
            context = SlotContext(CONTEXT_TABLE, op.argument, match)
            if op.consume:
                position += 1
        elif op.kind == OP_IF_IMM:
            if number_position != position:
                number = parse_unsigned(tokens[position])
                number_position = position
            if number.natural_bits == 0 or number.natural_bits > op.argument:
                pc = op.target
                continue
            contexts.append(context)
            context = SlotContext(CONTEXT_IMM, value=number_bits(number, op.argument))
            if op.consume:
                position += 1
        elif op.kind == OP_ELSE:
            contexts.append(context)
            context = SlotContext()
            if op.consume:
                position += 1
        else:
            raise FlatLangError(f"operación desconocida: {op.kind}")
        pc += 1
    return position
