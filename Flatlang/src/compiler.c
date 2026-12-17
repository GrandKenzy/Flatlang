#include "internal.h"

void fl_compile(FlContext *c, const FlSource sources[4]) {
    fl_vector_init(&c->definitions, sizeof(FlDefinition));
    fl_vector_init(&c->emitters, sizeof(FlEmitter));
    fl_vector_init(&c->data, sizeof(FlData));
    fl_vector_init(&c->tables, sizeof(FlTable));
    fl_vector_init(&c->rules, sizeof(FlBlock));
    fl_vector_init(&c->points, sizeof(FlBlock));
    for (size_t i = 0; i < 4; ++i)
        if (!sources[i].text && sources[i].length) fl_fail(c, "fuente nula con longitud no nula");
    fl_parse_core(c, sources[1]);
    fl_parse_data(c, sources[0]);
    fl_parse_orchestrator(c, sources[2]);
    c->phase = "CODE"; c->line = 0;
    FlVector lines = fl_lines(c, sources[3]);
    for (size_t i = 0; i < lines.length; ++i) {
        FlLine line = FL_AT(FlLine, lines, i);
        c->line = c->code_line = line.number;
        FlVector tokens = fl_tokens(c, line.text);
        FlText name = FL_AT(FlText, tokens, 0);
        size_t rule = fl_name(name) ? fl_index_find(&c->rule_names, fl_name_string(c, name)) : FL_NONE;
        if (rule == FL_NONE) fl_fail(c, "regla no definida");
        fl_execute(c, &FL_AT(FlBlock, c->rules, rule).program, tokens);
    }
    fl_append(c, &c->binary, &c->pushed);
    fl_append(c, &c->binary, &c->code);
}
