#include "internal.h"

void fl_load_project(FlContext *c, const char *linker, FlSource sources[4]) {
    static const char *roles[] = {"DATA", "CORE", "ORCH", "CODE"};
    c->phase = "linker";
    c->inputs[0] = fl_path_absolute(c, linker);
    const char *parent = fl_path_parent(c, c->inputs[0]);
    FlSource manifest = fl_file_read(c, c->inputs[0]);
    FlVector lines = fl_lines(c, manifest);
    size_t count = 0;
    for (size_t i = 0; i < lines.length; ++i) {
        FlLine line = FL_AT(FlLine, lines, i);
        c->line = line.number;
        FlVector tokens = fl_tokens(c, line.text);
        FlText *t = tokens.items;
        if (count == 4 && fl_equal(t[0], "DIRECTIVE")) {
            fl_project_directive(c, line.text, parent);
            continue;
        }
        if (count == 4) fl_fail(c, "sobran entradas");
        if (tokens.length != 2 || !fl_equal(t[0], roles[count]))
            fl_fail(c, "se esperaba %s ruta", roles[count]);
        const char *path = fl_path_join(c, parent, fl_name_string(c, t[1]));
        for (size_t j = 0; j <= count; ++j)
            if (fl_path_equal(c->inputs[j], path)) fl_fail(c, "ruta repetida: %s", path);
        c->inputs[++count] = path;
    }
    if (count != 4) fl_fail(c, "falta la entrada %s ruta", roles[count]);
    for (size_t i = 0; i < 4; ++i) sources[i] = fl_file_read(c, c->inputs[i + 1]);
}
