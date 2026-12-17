#include "internal.h"

static FlContext *begin(FlResult *result) {
    if (!result) return NULL;
    memset(result, 0, sizeof(*result));
    FlContext *c = calloc(1, sizeof(*c));
    if (!c) {
        result->status = 1; result->error = "memoria insuficiente";
    }
    return c;
}

static int finish(FlContext *c, FlResult *r) {
    r->owner = c;
    r->status = c->status;
    r->error = c->error;
    r->orch_line = c->orch_line;
    r->code_line = c->code_line;
    memcpy(r->inputs, c->inputs, sizeof(r->inputs));
    if (!c->status) {
        r->bytes = c->binary.data;
        r->bit_count = c->binary.bits;
        r->byte_count = c->binary.bits / 8 + (c->binary.bits % 8 != 0);
        r->data_bits = c->pushed.bits; r->code_bits = c->code.bits;
    }
    return r->status;
}

int fl_compile_sources(const FlSource sources[4], FlResult *result) {
    return fl_compile_sources_at(sources, NULL, result);
}

int fl_compile_sources_at(const FlSource sources[4], const char *base_directory, FlResult *result) {
    FlContext *c = begin(result);
    if (!c) return 1;
    if (!setjmp(c->abort)) {
        if (!sources) fl_fail(c, "se requieren cuatro fuentes");
        c->base_directory = base_directory ? fl_string(c, base_directory, strlen(base_directory)) : NULL;
        fl_compile(c, sources);
    }
    return finish(c, result);
}

int fl_build_memory(const char *const *paths, size_t count, FlResult *result) {
    FlContext *c = begin(result);
    if (!c) return 1;
    if (!setjmp(c->abort)) fl_build_package(c, paths, count);
    return finish(c, result);
}

int fl_compile_project(const char *linker_path, FlResult *result) {
    FlContext *c = begin(result);
    if (!c) return 1;
    if (!setjmp(c->abort)) {
        if (!linker_path) fl_fail(c, "se requiere un linker");
        FlSource sources[4] = {{0}};
        fl_load_project(c, linker_path, sources);
        fl_compile(c, sources);
    }
    return finish(c, result);
}

void fl_result_free(FlResult *result) {
    if (!result) return;
    FlContext *c = result->owner;
    if (c) { fl_memory_free(c); free(c); }
    memset(result, 0, sizeof(*result));
}

int fl_result_write(FlResult *result, const char *output_path) {
    if (!result || !result->owner) return 1;
    if (result->status) return result->status;
    FlContext *c = result->owner;
    c->phase = NULL; c->line = 0;
    if (!setjmp(c->abort)) {
        if (!output_path) fl_fail(c, "se requiere una ruta de salida");
        const char *absolute = fl_path_absolute(c, output_path);
        for (size_t i = 0; i < 5; ++i) {
            if (c->inputs[i] && fl_path_equal(c->inputs[i], absolute)) {
                c->status = 3;
                c->error = "el binario de salida debe ser distinto de los archivos del linker";
                longjmp(c->abort, 1);
            }
        }
        for (size_t i = 0; i < c->dependencies.length; ++i) {
            if (fl_path_equal(FL_AT(const char *, c->dependencies, i), absolute)) {
                c->status = 3;
                c->error = "el binario de salida debe ser distinto de las fuentes y paquetes LMEM";
                longjmp(c->abort, 1);
            }
        }
        size_t count = c->binary.bits / 8 + (c->binary.bits % 8 != 0);
        if (!fl_file_write(absolute, c->binary.data, count))
            fl_fail(c, "no se pudo escribir %s", output_path);
    }
    return finish(c, result);
}
