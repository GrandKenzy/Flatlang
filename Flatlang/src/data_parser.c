#include "internal.h"

void fl_parse_data(FlContext *c, FlSource source) {
    c->phase = "DATA"; c->line = 0;
    FlVector lines = fl_lines(c, source);
    for (size_t i = 0; i < lines.length; ++i) {
        FlLine line = FL_AT(FlLine, lines, i);
        c->line = line.number;
        FlVector tokens = fl_tokens(c, line.text);
        FlText *t = tokens.items;
        if (fl_equal(t[0], "PUSH")) {
            if (tokens.length != 2 || !fl_name(t[1])) fl_fail(c, "se esperaba PUSH nombre");
            const char *name = fl_name_string(c, t[1]);
            size_t id = fl_index_find(&c->data_names, name);
            if (id == FL_NONE) fl_fail(c, "espacio no definido: %s", name);
            fl_append(c, &c->pushed, &FL_AT(FlData, c->data, id).bits);
            continue;
        }
        const char *equals = memchr(line.text.data, '=', line.text.length);
        if (!equals) fl_fail(c, "se esperaba nombre ancho = valor");
        size_t at = (size_t)(equals - line.text.data);
        FlVector left = fl_tokens(c, fl_slice(line.text, 0, at));
        FlText right = fl_trim(fl_slice(line.text, at + 1, line.text.length - at - 1));
        t = left.items;
        if (left.length != 2 || !fl_name(t[0]) || fl_equal(t[0], "PUSH") || !right.length)
            fl_fail(c, "se esperaba nombre ancho = valor");
        const char *name = fl_name_string(c, t[0]);
        if (fl_index_find(&c->data_names, name) != FL_NONE) fl_fail(c, "reserva repetida: %s", name);
        size_t width = fl_width(c, t[1], false), natural;
        FlBits bits = fl_initial_value(c, right, width, &natural);
        FlData value = {name, bits, natural};
        fl_index_insert(c, &c->data_names, name, c->data.length);
        fl_vector_push(c, &c->data, &value);
    }
}
