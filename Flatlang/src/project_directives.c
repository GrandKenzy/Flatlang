#include "internal.h"

void fl_project_directive(FlContext *c, FlText line, const char *base) {
    FlText rest = fl_trim(fl_slice(line, 9, line.length - 9));
    if (!rest.length || rest.data[0] != '"')
        fl_fail(c, "se esperaba DIRECTIVE \"header.h\" PREFIJO");
    size_t end = 1;
    for (; end < rest.length; ++end) {
        if (rest.data[end] == '\\') { end++; continue; }
        if (rest.data[end] == '"') break;
    }
    if (end >= rest.length)
        fl_fail(c, "ruta DIRECTIVE sin cierre");
    FlText prefix = fl_trim(fl_slice(rest, end + 1, rest.length - end - 1));
    if (!fl_name(prefix) || end + 1 == rest.length ||
        (rest.data[end + 1] != ' ' && rest.data[end + 1] != '\t'))
        fl_fail(c, "DIRECTIVE requiere un prefijo válido y obligatorio");
    const char *path = fl_quoted_path(c, fl_slice(rest, 0, end + 1), "DIRECTIVE");
    fl_import_directive(c, fl_path_join(c, base, path), fl_name_string(c, prefix));
}
