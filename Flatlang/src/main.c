#include "internal.h"

static void usage(FILE *out) {
    fprintf(out, "FlatLang V1\nUso: flatlang [linker] [-o salida.bin]\n"
                 "     flatlang --build-mem tablas.flang [otras.flang ...] -o paquete.fmem\n");
}

static int compile(const char *const *files, size_t count, const char *output, bool build_memory) {
    const char *linker = count ? files[0] : "example/linker";
    FlResult result = {0};
    int status = build_memory ? fl_build_memory(files, count, &result) : fl_compile_project(linker, &result);
    if (status) {
        if (status == 2) printf("Error: %s\n", result.error);
        else fprintf(stderr, "Error: %s\n", result.error);
        fl_result_free(&result);
        return 1;
    }
    char *default_output = NULL;
    if (!output) {
        const char *path = result.inputs[0], *last = NULL;
        for (const char *at = path; *at; ++at) if (*at == '/' || *at == '\\') last = at;
        size_t length = last ? (size_t)(last - path) + 1 : 0;
        default_output = malloc(length + sizeof("flang.bin"));
        if (!default_output) { fl_result_free(&result); fprintf(stderr, "Error: memoria insuficiente\n"); return 1; }
        memcpy(default_output, path, length);
        memcpy(default_output + length, "flang.bin", sizeof("flang.bin"));
        output = default_output;
    }
    status = fl_result_write(&result, output);
    int exit_code = 0;
    if (status) {
        fprintf(stderr, "Error: %s\n", result.error);
        exit_code = status == 3 ? 2 : 1;
    } else if (build_memory) {
        printf("FMEM: %zu bytes escritos en %s\n", result.byte_count, output);
    } else {
        printf("Link order: DATA -> CORE -> ORCH -> CODE; %zu bits de DATA; %zu bits de CODE; %zu bytes escritos en %s\n",
               result.data_bits, result.code_bits, result.byte_count, output);
    }
    free(default_output);
    fl_result_free(&result);
    return exit_code;
}

static int run(int argc, char **argv) {
    const char **files = calloc((size_t)argc, sizeof(*files));
    if (!files) return 1;
    size_t count = 0;
    const char *output = NULL;
    bool options = true, build_memory = false;
    int status = 0;
    for (int i = 1; i < argc; ++i) {
        if (options && !strcmp(argv[i], "--")) { options = false; continue; }
        if (options && (!strcmp(argv[i], "-h") || !strcmp(argv[i], "--help"))) { usage(stdout); goto done; }
        if (options && !strcmp(argv[i], "--version")) { printf("FlatLang V1\n"); goto done; }
        if (options && !strcmp(argv[i], "--build-mem")) { build_memory = true; continue; }
        if (options && (!strcmp(argv[i], "-o") || !strcmp(argv[i], "--output"))) {
            if (++i >= argc) { status = 2; goto invalid; }
            output = argv[i];
        } else if (options && !strncmp(argv[i], "--output=", 9)) output = argv[i] + 9;
        else if (options && argv[i][0] == '-') { status = 2; goto invalid; }
        else files[count++] = argv[i];
    }
    if ((build_memory && (!count || !output)) || (!build_memory && count > 1)) {
        status = 2;
        goto invalid;
    }
    status = compile(files, count, output, build_memory);
    goto done;
invalid:
    usage(stderr);
done:
    free(files);
    return status;
}

int main(int argc, char **argv) {
    char **arguments = fl_arguments(&argc, argv);
    if (!arguments) { fprintf(stderr, "Error: argumentos inválidos\n"); return 1; }
    int status = run(argc, arguments);
    fl_arguments_free(argc, arguments);
    return status;
}
