#include "build_files.h"
#include "file_io.h"
#include "paths.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <direct.h>
#else
#include <sys/stat.h>
#endif

typedef struct {
    const char *path;
    const char *contents;
} RifBuildFile;

int rif_check_input(const char *input) {
    static const char *outputs[] = {
        RIF_BUILD_DIRECTORY "/orchestator.flang", RIF_BUILD_DIRECTORY "/data.flang",
        RIF_BUILD_DIRECTORY "/core.flang", RIF_BUILD_DIRECTORY "/code.flang",
        RIF_BUILD_DIRECTORY "/linker", RIF_TABLES_PATH, RIF_PACKAGE_PATH
    };
    for (size_t i = 0; i < sizeof(outputs) / sizeof(outputs[0]); ++i) {
        int same = rif_same_file(input, outputs[i]);
        if (same) {
            fprintf(stderr, "%s: la entrada debe ser distinta de los archivos generados\n", input);
            return 1;
        }
    }
    return 0;
}

static int write_build_file(const RifBuildFile *entry) {
    return rif_write_file(entry->path, entry->contents, strlen(entry->contents));
}

static int write_linker(const char *header) {
    static const char *path = RIF_BUILD_DIRECTORY "/linker";
    FILE *file = rif_open_file(path, "wb");
    if (!file) {
        perror(path);
        return 1;
    }
    int failed = fputs("DATA data.flang\nCORE core.flang\n"
                       "ORCH orchestator.flang\nCODE code.flang\nDIRECTIVE \"", file) == EOF;
    for (const char *p = header; *p && !failed; ++p) {
        if (*p == '"' || *p == '\\') failed = fputc('\\', file) == EOF;
        if (!failed) failed = fputc((unsigned char)*p, file) == EOF;
    }
    if (!failed) failed = fputs("\" RIF\n", file) == EOF;
    if (fclose(file) == EOF) failed = 1;
    if (failed) fprintf(stderr, "No se pudo escribir: %s\n", path);
    return failed;
}

int rif_activate_memory(void) {
    static const RifBuildFile orch = {
        RIF_BUILD_DIRECTORY "/orchestator.flang", "LMEM \"bloques.fmem\"\n"
    };
    return write_build_file(&orch);
}

int rif_prepare_build(const char *executable) {
    static const RifBuildFile files[] = {
        {RIF_BUILD_DIRECTORY "/orchestator.flang", ""},
        {RIF_BUILD_DIRECTORY "/data.flang", ""},
        {RIF_BUILD_DIRECTORY "/core.flang", ""},
        {RIF_BUILD_DIRECTORY "/code.flang", ""}
    };
#ifdef _WIN32
    int status = _mkdir(RIF_BUILD_DIRECTORY);
#else
    int status = mkdir(RIF_BUILD_DIRECTORY, 0700);
#endif
    if (status && errno != EEXIST) {
        perror(RIF_BUILD_DIRECTORY);
        return 1;
    }
    for (size_t i = 0; i < sizeof(files) / sizeof(files[0]); ++i)
        if (write_build_file(&files[i])) return 1;
    char *header = rif_directives_header(executable);
    if (!header) return 1;
    int failed = write_linker(header);
    free(header);
    return failed;
}
