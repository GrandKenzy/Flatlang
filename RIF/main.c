#include <stdio.h>
#include <stdlib.h>
#include "blocks.h"
#include "build_files.h"
#include "file_io.h"
#include "memory_build.h"

static int compile_rif(const char *input, const char *executable) {
    RifBuffer source = {0}, tables = {0};
    int failed = rif_read_file(input, &source);
    if (!failed) failed = rif_parse_blocks(&source, input, &tables);
    if (!failed) failed = rif_check_input(input);
    if (!failed) failed = rif_prepare_build(executable);
    if (!failed) failed = rif_write_file(RIF_TABLES_PATH, tables.data, tables.length);
    if (!failed) failed = rif_build_memory(RIF_TABLES_PATH, RIF_PACKAGE_PATH);
    if (!failed) failed = rif_activate_memory();
    rif_buffer_free(&tables);
    rif_buffer_free(&source);
    return failed;
}

int main(int argc, char *argv[]) {
    if (argc != 2) {
        fprintf(stderr, "Uso: %s \"archivo.rif\"\n", argv[0]);
        return 1;
    }

    char *input = rif_input_argument(argv[1]);
    if (!input) {
        fprintf(stderr, "No se pudo obtener la ruta del archivo RIF\n");
        return 1;
    }
    int failed = compile_rif(input, argv[0]);
    free(input);
    if (failed) return 1;

    puts("Hello");
    return 0;
}
