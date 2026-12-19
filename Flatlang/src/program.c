#include "internal.h"

enum { BLOCK_SLOT, BLOCK_JUMP };
typedef struct {
    size_t line, table, pending;
    int context, block_kind;
    FlVector ends;
    bool has_else;
} ConditionFrame;
typedef struct { FlContext *c; FlProgram *program; FlVector frames; } Builder;

static FlInstruction instruction(int kind, size_t line) {
    FlInstruction result = {0};
    result.kind = kind; result.line = line; result.name = "";
    result.argument = result.column = result.target = FL_NONE;
    result.consume = true;
    return result;
}

void fl_program_init(FlContext *c, FlProgram *p) {
    fl_vector_init(&p->instructions, sizeof(FlInstruction));
    fl_vector_init(&p->patterns, sizeof(FlBits));
    fl_vector_init(&p->choices, sizeof(FlChoice));
    fl_vector_init(&p->slots, sizeof(FlSlot));
    fl_vector_init(&p->replacements, sizeof(FlReplace));
    fl_vector_init(&p->messages, sizeof(const char *));
    FlBits prefix = {0};
    fl_vector_push(c, &p->patterns, &prefix);
    FlInstruction op = instruction(OP_BITS, 0);
    op.argument = 0;
    fl_vector_push(c, &p->instructions, &op);
}

static FlBits *emitter_output(Builder *b) {
    FlProgram *p = b->program;
    if (p->instructions.length) {
        FlInstruction last = FL_AT(FlInstruction, p->instructions, p->instructions.length - 1);
        if (last.kind == OP_BITS) return &FL_AT(FlBits, p->patterns, last.argument);
    }
    FlInstruction op = instruction(OP_BITS, b->c->line);
    op.argument = p->patterns.length;
    fl_vector_push(b->c, &p->instructions, &op);
    return fl_vector_push(b->c, &p->patterns, NULL);
}

static FlInstruction condition_test(Builder *b, FlVector tokens) {
    FlContext *c = b->c;
    FlText *t = tokens.items;
    if (tokens.length >= 2 && fl_equal(t[1], "IMM")) {
        if (tokens.length != 3) fl_fail(c, "se esperaba condición IMM ancho");
        FlInstruction op = instruction(OP_IF_IMM, c->line);
        op.argument = fl_width(c, t[2], true);
        return op;
    }
    if (tokens.length != 2 || !t[1].length || t[1].data[0] != '$')
        fl_fail(c, "se esperaba condición $tabla.columna");
    const char *dot = memchr(t[1].data, '.', t[1].length);
    if (!dot) fl_fail(c, "se esperaba condición $tabla.columna");
    size_t at = (size_t)(dot - t[1].data);
    FlText table_text = fl_slice(t[1], 1, at - 1);
    FlText column_text = fl_slice(t[1], at + 1, t[1].length - at - 1);
    if (!fl_name(table_text) || !fl_name(column_text)) fl_fail(c, "referencia de tabla inválida");
    const char *name = fl_name_string(c, table_text);
    size_t table = fl_index_find(&c->table_names, name);
    if (table == FL_NONE) fl_fail(c, "tabla no definida: %s", name);
    FlInstruction op = instruction(OP_IF, c->line);
    op.argument = table;
    op.column = fl_column(c, &FL_AT(FlTable, c->tables, table), fl_name_string(c, column_text));
    return op;
}

static void conditional(Builder *b, FlVector tokens) {
    FlContext *c = b->c;
    FlProgram *p = b->program;
    FlText keyword = FL_AT(FlText, tokens, 0);
    bool jump = fl_equal(keyword, "JUMPIF") || fl_equal(keyword, "JUMPELIF") ||
                fl_equal(keyword, "JUMPELSE") || fl_equal(keyword, "JUMPEND");
    int block_kind = jump ? BLOCK_JUMP : BLOCK_SLOT;
    const char *opening = jump ? "JUMPIF" : "IFSLOT";
    const char *ending = jump ? "JUMPEND" : "ENDIFSLOT";
    bool begins = fl_equal(keyword, "IFSLOT") || fl_equal(keyword, "JUMPIF");
    bool otherwise = fl_equal(keyword, "ELSESLOT") || fl_equal(keyword, "JUMPELSE");
    if (begins) {
        FlInstruction test = condition_test(b, tokens);
        test.consume = !jump;
        ConditionFrame frame = {0};
        frame.line = c->line; frame.pending = p->instructions.length;
        frame.context = test.kind == OP_IF_IMM ? CONTEXT_IMM : CONTEXT_TABLE;
        frame.table = frame.context == CONTEXT_TABLE ? test.argument : FL_NONE;
        frame.block_kind = block_kind;
        fl_vector_init(&frame.ends, sizeof(size_t));
        fl_vector_push(c, &b->frames, &frame);
        fl_vector_push(c, &p->instructions, &test);
        return;
    }
    if (!b->frames.length) fl_fail(c, "condición sin %s", opening);
    ConditionFrame *frame = &FL_AT(ConditionFrame, b->frames, b->frames.length - 1);
    if (frame->block_kind != block_kind) fl_fail(c, "se requiere un bloque %s", opening);
    if ((otherwise || fl_equal(keyword, ending)) && tokens.length != 1)
        fl_fail(c, "la palabra no recibe argumentos");
    if (fl_equal(keyword, ending)) {
        size_t end = p->instructions.length;
        FlInstruction op = instruction(OP_END, c->line);
        fl_vector_push(c, &p->instructions, &op);
        if (frame->pending != FL_NONE)
            FL_AT(FlInstruction, p->instructions, frame->pending).target = end + 1;
        for (size_t i = 0; i < frame->ends.length; ++i)
            FL_AT(FlInstruction, p->instructions, FL_AT(size_t, frame->ends, i)).target = end;
        b->frames.length--;
    } else {
        if (frame->has_else) fl_fail(c, "rama después de %s", jump ? "JUMPELSE" : "ELSESLOT");
        size_t end_jump = p->instructions.length;
        fl_vector_push(c, &frame->ends, &end_jump);
        FlInstruction op = instruction(OP_BRANCH, c->line);
        fl_vector_push(c, &p->instructions, &op);
        FL_AT(FlInstruction, p->instructions, frame->pending).target = p->instructions.length;
        if (otherwise) {
            frame->pending = FL_NONE; frame->context = CONTEXT_NONE;
            frame->table = FL_NONE; frame->has_else = true;
            op = instruction(OP_ELSE, c->line);
            op.consume = !jump;
        } else {
            op = condition_test(b, tokens);
            op.consume = !jump;
            frame->pending = p->instructions.length;
            frame->context = op.kind == OP_IF_IMM ? CONTEXT_IMM : CONTEXT_TABLE;
            frame->table = frame->context == CONTEXT_TABLE ? op.argument : FL_NONE;
        }
        fl_vector_push(c, &p->instructions, &op);
    }
}

static int field(Builder *b, FlText token, size_t *column, const char **name) {
    FlContext *c = b->c;
    if (token.length < 2 || token.data[0] != '?' || !fl_name(fl_slice(token, 1, token.length - 1)))
        fl_fail(c, "se esperaba un campo ?nombre");
    *name = fl_name_string(c, fl_slice(token, 1, token.length - 1));
    if (!b->frames.length) fl_fail(c, "se requiere un contexto de condición");
    ConditionFrame *frame = &FL_AT(ConditionFrame, b->frames, b->frames.length - 1);
    if (frame->context == CONTEXT_NONE) fl_fail(c, "se requiere un contexto de condición");
    if (frame->context == CONTEXT_IMM) {
        if (strcmp(*name, "value")) fl_fail(c, "el contexto IMM solo expone ?value");
        *column = FL_NONE;
    } else *column = fl_column(c, &FL_AT(FlTable, c->tables, frame->table), *name);
    return frame->context;
}

static void parse_slot(Builder *b, FlText line) {
    FlContext *c = b->c; FlProgram *p = b->program;
    FlText rest = fl_trim(fl_slice(line, 4, line.length - 4));
    size_t start = 0, first = p->choices.length;
    for (size_t i = 0; i <= rest.length; ++i) {
        if (i != rest.length && rest.data[i] != ',') continue;
        FlText token = fl_trim(fl_slice(rest, start, i - start));
        if (!fl_name(token)) fl_fail(c, "se esperaba SLOT nombre[, nombre...]");
        const char *name = fl_name_string(c, token);
        size_t point = fl_index_find(&c->point_names, name);
        if (point == FL_NONE) fl_fail(c, "SLOT referencia un punto no definido: %s", name);
        bool repeated = false;
        for (size_t j = first; j < p->choices.length; ++j)
            if (FL_AT(FlChoice, p->choices, j).point == point) repeated = true;
        if (!repeated) {
            FlChoice choice = {name, point};
            fl_vector_push(c, &p->choices, &choice);
        }
        start = i + 1;
    }
    FlSlot slot = {first, p->choices.length - first, b->frames.length};
    FlInstruction op = instruction(OP_SLOT, c->line);
    op.argument = p->slots.length;
    fl_vector_push(c, &p->slots, &slot);
    fl_vector_push(c, &p->instructions, &op);
}

static void parse_set(Builder *b, FlVector tokens) {
    FlContext *c = b->c;
    FlText *t = tokens.items;
    if (tokens.length != 3) fl_fail(c, "se esperaba SET ?campo dato");
    FlInstruction op = instruction(OP_SET, c->line);
    if (field(b, t[1], &op.column, &op.name) != CONTEXT_TABLE)
        fl_fail(c, "SET requiere una fila de @DTABLE");
    ConditionFrame frame = FL_AT(ConditionFrame, b->frames, b->frames.length - 1);
    FlTable *table = &FL_AT(FlTable, c->tables, frame.table);
    if (!table->writable) fl_fail(c, "SET: tabla de solo lectura: %s", table->name);
    if (t[2].data[0] == '?') {
        op.kind = OP_SET_FIELD;
        field(b, t[2], &op.argument, &op.name);
    } else {
        FlBits bits = fl_operand(c, t[2]);
        op.argument = b->program->patterns.length;
        fl_vector_push(c, &b->program->patterns, &bits);
    }
    fl_vector_push(c, &b->program->instructions, &op);
}

static void parse_replace(Builder *b, FlVector tokens) {
    FlContext *c = b->c; FlProgram *p = b->program;
    FlText *t = tokens.items;
    if (tokens.length != 4) fl_fail(c, "se esperaba REPLACE ancho offset dato");
    FlReplace spec = {0};
    spec.width = fl_width(c, t[1], false);
    if (!t[2].length) fl_fail(c, "REPLACE requiere offset decimal");
    for (size_t i = 0; i < t[2].length; ++i) {
        unsigned digit = (unsigned char)t[2].data[i] - (unsigned)'0';
        if (digit > 9 || spec.offset > (UINT64_MAX - digit) / 10)
            fl_fail(c, "offset de REPLACE inválido o mayor de 64 bits");
        spec.offset = spec.offset * 10 + digit;
    }
    if (t[3].length && t[3].data[0] == '?') {
        int kind = field(b, t[3], &spec.source, &spec.name);
        spec.source_kind = kind == CONTEXT_IMM ? SOURCE_IMM : SOURCE_TABLE;
    } else {
        FlBits bits = fl_operand(c, t[3]);
        if (bits.bits != spec.width) fl_fail(c, "REPLACE espera %zu bits; recibió %zu", spec.width, bits.bits);
        spec.source_kind = SOURCE_PATTERN; spec.source = p->patterns.length;
        spec.name = fl_name_string(c, t[3]);
        fl_vector_push(c, &p->patterns, &bits);
    }
    FlInstruction op = instruction(OP_REPLACE, c->line);
    op.argument = p->replacements.length;
    fl_vector_push(c, &p->replacements, &spec);
    fl_vector_push(c, &p->instructions, &op);
}

void fl_compile_block(FlContext *c, FlBlock *block) {
    Builder b = {c, &block->program, {0}};
    fl_vector_init(&b.frames, sizeof(ConditionFrame));
    FlProgram *p = b.program;
    for (size_t i = 0; i < block->source.length; ++i) {
        FlLine line = FL_AT(FlLine, block->source, i);
        c->line = line.number;
        FlVector tokens = fl_tokens(c, line.text);
        FlText *t = tokens.items;
        FlInstruction op;
        if (fl_equal(t[0], "SLOT")) parse_slot(&b, line.text);
        else if (fl_equal(t[0], "SET") && !(tokens.length == 2 &&
                 fl_index_find(&c->emitter_names, "SET") != FL_NONE)) parse_set(&b, tokens);
        else if (fl_equal(t[0], "REPLACE")) parse_replace(&b, tokens);
        else if (fl_equal(t[0], "JUMP")) {
            if (tokens.length != 2 || !fl_name(t[1])) fl_fail(c, "se esperaba JUMP nombre_de_POINT");
            op = instruction(OP_POINT_JUMP, c->line); op.name = fl_name_string(c, t[1]);
            op.argument = fl_index_find(&c->point_names, op.name);
            if (op.argument == FL_NONE) fl_fail(c, "punto no definido: %s", op.name);
            fl_vector_push(c, &p->instructions, &op);
        } else if (fl_equal(t[0], "FERROR")) {
            const char *message = fl_message(c, fl_slice(line.text, 6, line.text.length - 6));
            op = instruction(OP_FERROR, c->line); op.argument = p->messages.length;
            fl_vector_push(c, &p->messages, &message);
            fl_vector_push(c, &p->instructions, &op);
        } else if (fl_equal(t[0], "PUT")) {
            if (tokens.length != 2 && tokens.length != 3) fl_fail(c, "se esperaba PUT ?campo [LE|BE]");
            op = instruction(OP_PUT, c->line);
            int kind = field(&b, t[1], &op.argument, &op.name);
            if (kind == CONTEXT_IMM) op.kind = OP_PUT_IMM;
            if (tokens.length == 3) {
                if (fl_equal(t[2], "LE")) op.order = ORDER_LE;
                else if (fl_equal(t[2], "BE")) op.order = ORDER_BE;
                else fl_fail(c, "PUT solo admite LE o BE");
            }
            fl_vector_push(c, &p->instructions, &op);
        } else if (fl_equal(t[0], "IFSLOT") || fl_equal(t[0], "ELIFSLOT") ||
                   fl_equal(t[0], "ELSESLOT") || fl_equal(t[0], "ENDIFSLOT") ||
                   fl_equal(t[0], "JUMPIF") || fl_equal(t[0], "JUMPELIF") ||
                   fl_equal(t[0], "JUMPELSE") || fl_equal(t[0], "JUMPEND")) conditional(&b, tokens);
        else fl_emit_line(c, line.text, emitter_output(&b));
    }
    if (b.frames.length) {
        ConditionFrame frame = FL_AT(ConditionFrame, b.frames, b.frames.length - 1);
        c->line = frame.line;
        fl_fail(c, "falta %s", frame.block_kind == BLOCK_JUMP ? "JUMPEND" : "ENDIFSLOT");
    }
    block->source.length = 0;
}
