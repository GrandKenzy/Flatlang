#ifndef FLATLANG_H
#define FLATLANG_H

#include <stddef.h>
#include <stdint.h>

#if defined(_WIN32) && defined(FL_SHARED)
#define FL_API __declspec(dllexport)
#else
#define FL_API
#endif

typedef struct {
    /* UTF-8 source bytes. length excludes any trailing terminator. */
    const char *text;
    size_t length;
} FlSource;

typedef struct {
    const uint8_t *bytes;
    size_t byte_count;
    size_t bit_count;
    size_t data_bits;
    size_t code_bits;
    int status; /* 0 success, 1 error, 2 FERROR, 3 output aliases an input */
    const char *error;
    size_t orch_line;
    size_t code_line;
    const char *inputs[5];
    void *owner;
} FlResult;

/* Sources are positional DATA, CORE, ORCH, CODE. Embedded NUL is length bounded.
   Each call initializes result and returns its status. Release a previous result
   before reusing it, including after errors. Inputs need only live for the call.
   Separate results may be compiled concurrently; there is no global state. */
FL_API int fl_compile_sources(const FlSource sources[4], FlResult *result);
/* Explicit origin for relative LMEM paths; the legacy entry point uses cwd. */
FL_API int fl_compile_sources_at(const FlSource sources[4], const char *base_directory, FlResult *result);
FL_API int fl_compile_project(const char *linker_path, FlResult *result);
/* Table-only source files, in order. Result bytes contain a portable .fmem. */
FL_API int fl_build_memory(const char *const *paths, size_t count, FlResult *result);
/* Rejects input aliases (status 3), writes only an already successful result. */
FL_API int fl_result_write(FlResult *result, const char *output_path);
/* All result pointers remain valid until this call. Safe on NULL, a zero result,
   or an already released result. Do not copy ownership or free individual fields. */
FL_API void fl_result_free(FlResult *result);

#endif
