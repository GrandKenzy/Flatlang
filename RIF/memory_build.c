#include "memory_build.h"
#include "flatlang.h"
#include <stdio.h>

int rif_build_memory(const char *tables_path, const char *package_path) {
    const char *sources[] = {tables_path};
    FlResult result = {0};
    int status = fl_build_memory(sources, 1, &result);
    if (!status) status = fl_result_write(&result, package_path);
    if (status) fprintf(stderr, "%s: %s\n", tables_path,
                        result.error ? result.error : "no se pudo generar FMEM");
    fl_result_free(&result);
    return status != 0;
}
