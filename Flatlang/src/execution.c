#include "internal.h"

typedef struct {
    size_t program, pc, context_depth;
    FlSlotContext context;
} SlotFrame;

static FlBits table_pattern(FlContext *c, FlSlotContext context, size_t column, const char *operation) {
    if (context.kind != CONTEXT_TABLE) fl_fail(c, "%s sin contexto de fila", operation);
    FlTable *table = &FL_AT(FlTable, c->tables, context.table);
    return fl_table_pattern(c, table, context.row, column, operation);
}

void fl_execute(FlContext *c, FlProgram *program, FlVector tokens) {
    FlProgram *root = program;
    size_t pc = 0, program_id = FL_NONE, position = 1, start = c->code.bits;
    FlSlotContext context = {0};
    FlVector contexts = {0}, frames = {0};
    fl_vector_init(&contexts, sizeof(FlSlotContext));
    fl_vector_init(&frames, sizeof(SlotFrame));
    size_t *jump_positions = NULL, number_position = FL_NONE;
    FlNumber number = {0};
    while (true) {
        if (pc >= program->instructions.length) {
            if (!frames.length) break;
            SlotFrame frame = FL_AT(SlotFrame, frames, --frames.length);
            program_id = frame.program;
            program = program_id == FL_NONE ? root : &FL_AT(FlBlock, c->points, program_id).program;
            pc = frame.pc; context = frame.context; contexts.length = frame.context_depth;
            continue;
        }
        FlInstruction op = FL_AT(FlInstruction, program->instructions, pc);
        switch (op.kind) {
        case OP_BITS:
            fl_append(c, &c->code, &FL_AT(FlBits, program->patterns, op.argument));
            break;
        case OP_FERROR:
            fl_forced(c, FL_AT(const char *, program->messages, op.argument), op.line);
        case OP_SET:
        case OP_SET_FIELD: {
            if (context.kind != CONTEXT_TABLE) fl_fail(c, "SET sin contexto de fila");
            FlBits bits = op.kind == OP_SET_FIELD ? table_pattern(c, context, op.argument, "SET")
                                                 : FL_AT(FlBits, program->patterns, op.argument);
            fl_table_set(c, &FL_AT(FlTable, c->tables, context.table), context.row, op.column, bits);
            break;
        }
        case OP_PUT: {
            FlBits bits = table_pattern(c, context, op.argument, "PUT");
            fl_ordered(c, &c->code, &bits, op.order);
            break;
        }
        case OP_PUT_IMM:
            if (context.kind != CONTEXT_IMM) fl_fail(c, "PUT sin contexto IMM");
            fl_ordered(c, &c->code, &context.value, op.order);
            break;
        case OP_REPLACE: {
            FlReplace spec = FL_AT(FlReplace, program->replacements, op.argument);
            FlBits bits;
            if (spec.source_kind == SOURCE_PATTERN) bits = FL_AT(FlBits, program->patterns, spec.source);
            else if (spec.source_kind == SOURCE_IMM) {
                if (context.kind != CONTEXT_IMM) fl_fail(c, "REPLACE sin contexto IMM");
                bits = context.value;
            } else bits = table_pattern(c, context, spec.source, "REPLACE");
            fl_replace(c, &c->code, start, &spec, &bits);
            break;
        }
        case OP_BRANCH:
            pc = op.target;
            continue;
        case OP_POINT_JUMP:
            if (!jump_positions) {
                jump_positions = fl_alloc(c, c->points.length * sizeof(size_t));
                for (size_t i = 0; i < c->points.length; ++i) jump_positions[i] = FL_NONE;
            }
            if (jump_positions[op.argument] == position)
                fl_fail(c, "ciclo de JUMP hacia %s sin consumir slots", op.name);
            jump_positions[op.argument] = position;
            program_id = op.argument;
            program = &FL_AT(FlBlock, c->points, program_id).program;
            pc = 0;
            context = (FlSlotContext){0};
            contexts.length = frames.length = 0;
            continue;
        case OP_END:
            if (!contexts.length) fl_fail(c, "pila de contextos inválida");
            context = FL_AT(FlSlotContext, contexts, --contexts.length);
            break;
        default: {
            if (position >= tokens.length) fl_fail(c, "falta el slot %zu", position);
            FlText operand = FL_AT(FlText, tokens, position);
            if (op.kind == OP_SLOT) {
                FlSlot slot = FL_AT(FlSlot, program->slots, op.argument);
                size_t matched = FL_NONE;
                for (size_t i = slot.first; i < slot.first + slot.count; ++i) {
                    FlChoice choice = FL_AT(FlChoice, program->choices, i);
                    if (fl_equal(operand, choice.name)) { matched = choice.point; break; }
                }
                if (matched == FL_NONE) fl_fail(c, "slot %zu no coincide con sus alternativas", position);
                position++;
                FlProgram *target = &FL_AT(FlBlock, c->points, matched).program;
                if (target->instructions.length == 1 &&
                    FL_AT(FlInstruction, target->instructions, 0).kind == OP_BITS) {
                    fl_append(c, &c->code, &FL_AT(FlBits, target->patterns, 0));
                } else {
                    SlotFrame frame = {program_id, pc + 1, contexts.length, context};
                    fl_vector_push(c, &frames, &frame);
                    program_id = matched; program = target; pc = 0;
                    context = (FlSlotContext){0};
                    continue;
                }
            } else if (op.kind == OP_IF) {
                size_t row = FL_NONE;
                if (fl_name(operand) || fl_literal_valid(operand))
                    row = fl_table_match(c, &FL_AT(FlTable, c->tables, op.argument),
                                         op.column, fl_name_string(c, operand));
                if (row == FL_NONE) { pc = op.target; continue; }
                fl_vector_push(c, &contexts, &context);
                context = (FlSlotContext){CONTEXT_TABLE, op.argument, row, {0}};
                if (op.consume) position++;
            } else if (op.kind == OP_IF_IMM) {
                if (number_position != position) {
                    number = fl_number(c, operand, 0);
                    number_position = position;
                }
                if (!number.natural_bits || number.natural_bits > op.argument) {
                    pc = op.target; continue;
                }
                fl_vector_push(c, &contexts, &context);
                context = (FlSlotContext){0};
                context.kind = CONTEXT_IMM;
                context.value = fl_number_bits(c, number, op.argument);
                if (op.consume) position++;
            } else if (op.kind == OP_ELSE) {
                fl_vector_push(c, &contexts, &context);
                context = (FlSlotContext){0};
                if (op.consume) position++;
            } else fl_fail(c, "operación desconocida: %d", op.kind);
            break;
        }
        }
        pc++;
    }
    if (position < tokens.length) fl_fail(c, "slot %zu inesperado", position);
}
