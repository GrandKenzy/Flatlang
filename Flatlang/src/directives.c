#include "internal.h"
#include "directive_args.h"
#include "../natdirs/main.h"

typedef struct {
    const char *prefix;
    const char *name;
    const char *signature;
    void (*invoke)(FlContext *context, const FlArg *arguments);
} FlNativeDirective;

typedef struct {
    const char *header, *prefix;
    const char *const *sources;
    size_t count;
} FlDirectiveModule;

#include "native_registry.h"

void fl_import_directive(FlContext *c, const char *header, const char *prefix) {
    if (fl_index_find(&c->directive_prefixes, prefix) != FL_NONE)
        fl_fail(c, "prefijo de directiva repetido: %s", prefix);
    for (size_t i = 0; directive_modules[i].header; ++i) {
        const FlDirectiveModule *module = &directive_modules[i];
        if (strcmp(module->prefix, prefix)) continue;
        const char *compiled = fl_path_absolute(c, module->header);
        if (!fl_path_equal(compiled, header)) continue;
        fl_file_read(c, header);
        fl_dependency(c, header);
        for (size_t j = 0; j < module->count; ++j)
            fl_dependency(c, fl_path_absolute(c, module->sources[j]));
        fl_index_insert(c, &c->directive_prefixes, prefix, i);
        return;
    }
    fl_fail(c, "DIRECTIVE %s no fue compilada con este motor; configure FL_PROJECT_LINKER", prefix);
}

/* Directives execute while reading ORCH and never enter a block's program. */
bool fl_directive(FlContext *c, FlText line) {
    if (!line.length || line.data[0] != '#') return false;
    if (c->tables_only) fl_fail(c, "las directivas solo se permiten en ORCH");
    FlVector tokens = fl_tokens(c, line);
    FlText token = FL_AT(FlText, tokens, 0);
    FlText name = fl_slice(token, 1, token.length - 1);
    for (size_t i = 0; native_directives[i].name; ++i) {
        const FlNativeDirective *directive = &native_directives[i];
        size_t expected = 1;
        if (directive->prefix[0]) {
            if (!fl_equal(name, directive->prefix)) continue;
            if (fl_index_find(&c->directive_prefixes, directive->prefix) == FL_NONE)
                fl_fail(c, "prefijo de directiva no declarado en el linker: %s", directive->prefix);
            if (tokens.length < 2) fl_fail(c, "#%s requiere una llamada", directive->prefix);
            if (!fl_equal(FL_AT(FlText, tokens, 1), directive->name)) continue;
            expected = 2;
        } else if (!fl_equal(name, directive->name)) continue;
        FlText last = FL_AT(FlText, tokens, expected - 1);
        size_t offset = (size_t)(last.data - line.data) + last.length;
        FlText rest = fl_trim(fl_slice(line, offset, line.length - offset));
        const FlArg *args = fl_directive_args(c, rest, directive->name, directive->signature);
        directive->invoke(c, args);
        return true;
    }
    fl_fail(c, "directiva desconocida: %s", fl_name_string(c, line));
}
