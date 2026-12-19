#include "fmem_format.h"

void fl_dependency(FlContext *c, const char *path) {
    if (!c->dependencies.item_size) fl_vector_init(&c->dependencies, sizeof(const char *));
    for (size_t i = 0; i < c->dependencies.length; ++i)
        if (fl_path_equal(FL_AT(const char *, c->dependencies, i), path)) return;
    fl_vector_push(c, &c->dependencies, &path);
}

const char *fl_quoted_path(FlContext *c, FlText token, const char *label) {
    token = fl_trim(token);
    if (!token.length || token.data[0] != '"') fl_fail(c, "se esperaba %s \"ruta\"", label);
    FlVector chars = {0};
    fl_vector_init(&chars, sizeof(char));
    for (size_t i = 1; i < token.length; ++i) {
        char ch = token.data[i];
        if (ch == '"') {
            if (i + 1 != token.length || !chars.length)
                fl_fail(c, "ruta %s vacía o con texto adicional", label);
            return fl_string(c, chars.items, chars.length);
        }
        if (ch == '\\') {
            if (++i == token.length || (token.data[i] != '"' && token.data[i] != '\\'))
                fl_fail(c, "escape de ruta %s inválido", label);
            ch = token.data[i];
        }
        if (!ch) fl_fail(c, "ruta %s con NUL", label);
        fl_vector_push(c, &chars, &ch);
    }
    fl_fail(c, "ruta %s sin cierre", label);
}

void fl_load_memory(FlContext *c, FlText argument) {
    const char *base = c->inputs[3] ? fl_path_parent(c, c->inputs[3]) :
        c->base_directory ? c->base_directory : ".";
    const char *path = fl_path_join(c, base, fl_quoted_path(c, argument, "LMEM"));
    fl_dependency(c, path);
    fl_read_package(c, fl_file_read_exact(c, path));
}

void fl_build_package(FlContext *c, const char *const *paths, size_t count) {
    if (!paths || !count) fl_fail(c, "se requieren fuentes de tablas");
    fl_vector_init(&c->tables, sizeof(FlTable));
    fl_vector_init(&c->rules, sizeof(FlBlock));
    fl_vector_init(&c->points, sizeof(FlBlock));
    c->tables_only = true;
    for (size_t i = 0; i < count; ++i) {
        if (!paths[i]) fl_fail(c, "ruta de tablas nula");
        const char *path = fl_path_absolute(c, paths[i]);
        fl_dependency(c, path);
        if (!i) c->inputs[0] = path;
        fl_parse_orchestrator(c, fl_file_read(c, path));
    }
    fl_write_package(c);
}
