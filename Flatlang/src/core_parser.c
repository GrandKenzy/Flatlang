#include "internal.h"

void fl_parse_core(FlContext *c, FlSource source) {
    c->phase = "CORE"; c->line = 0;
    FlVector lines = fl_lines(c, source);
    for (size_t i = 0; i < lines.length; ++i) {
        FlLine line = FL_AT(FlLine, lines, i);
        c->line = line.number;
        FlVector tokens = fl_tokens(c, line.text);
        FlText *t = tokens.items;
        if (fl_equal(t[0], "DEFINE")) {
            if (tokens.length != 3 || !fl_name(t[1]) || fl_equal(t[1], "NLL"))
                fl_fail(c, "se esperaba DEFINE nombre bits");
            const char *name = fl_name_string(c, t[1]);
            if (fl_index_find(&c->definition_names, name) != FL_NONE)
                fl_fail(c, "definición repetida: %s", name);
            FlBits bits = {0};
            if (!fl_equal(t[2], "NLL")) bits = fl_literal(c, t[2]);
            FlDefinition definition = {name, bits};
            fl_index_insert(c, &c->definition_names, name, c->definitions.length);
            fl_vector_push(c, &c->definitions, &definition);
        } else if (fl_equal(t[0], "EMISOR")) {
            if (tokens.length != 3 || !fl_name(t[1])) fl_fail(c, "se esperaba EMISOR nombre ancho");
            const char *name = fl_name_string(c, t[1]);
            if (fl_index_find(&c->emitter_names, name) != FL_NONE) fl_fail(c, "emisor repetido: %s", name);
            size_t width = 0;
            if (!fl_equal(t[2], "NLL")) {
                if (fl_name(t[2])) {
                    size_t id = fl_index_find(&c->definition_names, fl_name_string(c, t[2]));
                    if (id == FL_NONE) fl_fail(c, "ancho de emisor no definido");
                    width = FL_AT(FlDefinition, c->definitions, id).bits.bits;
                } else width = fl_literal(c, t[2]).bits;
            }
            FlEmitter emitter = {name, width};
            fl_index_insert(c, &c->emitter_names, name, c->emitters.length);
            fl_vector_push(c, &c->emitters, &emitter);
        } else fl_fail(c, "se esperaba DEFINE o EMISOR");
    }
}

void fl_emit_line(FlContext *c, FlText line, FlBits *out) {
    FlVector tokens = fl_tokens(c, line);
    if (tokens.length != 2) fl_fail(c, "se esperaba EMISOR bits en una línea");
    FlText *t = tokens.items;
    const char *name = fl_name_string(c, t[0]);
    size_t id = fl_index_find(&c->emitter_names, name);
    if (id == FL_NONE) fl_fail(c, "emisor no definido: %s", name);
    FlBits bits = fl_operand(c, t[1]);
    size_t width = FL_AT(FlEmitter, c->emitters, id).width;
    if (width != bits.bits) fl_fail(c, "%s espera %zu bits; recibió %zu", name, width, bits.bits);
    fl_append(c, out, &bits);
}
