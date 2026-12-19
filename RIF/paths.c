#ifndef _WIN32
#define _XOPEN_SOURCE 700
#endif

#include "paths.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#endif

#ifndef RIF_DIRECTIVES_HEADER
static char *executable_path(const char *executable) {
#ifdef _WIN32
    (void)executable;
    wchar_t wide[32768];
    DWORD length = GetModuleFileNameW(NULL, wide, 32768);
    if (!length || length >= 32768) return NULL;
    int count = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, wide, -1,
                                    NULL, 0, NULL, NULL);
    if (!count) return NULL;
    char *path = malloc((size_t)count);
    if (!path) return NULL;
    if (!WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, wide, -1,
                            path, count, NULL, NULL)) {
        free(path);
        return NULL;
    }
    for (char *p = path; *p; ++p)
        if (*p == '\\') *p = '/';
    return path;
#elif defined(__linux__)
    (void)executable;
    size_t capacity = 256;
    for (;;) {
        char *path = malloc(capacity + 1);
        if (!path) return NULL;
        ssize_t count = readlink("/proc/self/exe", path, capacity);
        if (count < 0) { free(path); return NULL; }
        if ((size_t)count < capacity) {
            path[count] = '\0';
            return path;
        }
        free(path);
        if (capacity > (size_t)-1 / 2 - 1) return NULL;
        capacity *= 2;
    }
#elif defined(__APPLE__)
    (void)executable;
    uint32_t size = 0;
    _NSGetExecutablePath(NULL, &size);
    char *path = malloc(size);
    if (!path) return NULL;
    if (_NSGetExecutablePath(path, &size)) { free(path); return NULL; }
    char *resolved = realpath(path, NULL);
    free(path);
    return resolved;
#else
    return realpath(executable, NULL);
#endif
}
#endif

char *rif_directives_header(const char *executable) {
#ifdef RIF_DIRECTIVES_HEADER
    (void)executable;
    static const char configured[] = RIF_DIRECTIVES_HEADER;
    char *header = malloc(sizeof(configured));
    if (header) memcpy(header, configured, sizeof(configured));
    else fprintf(stderr, "Memoria insuficiente para la ruta de directivas RIF\n");
    return header;
#else
    char *path = executable_path(executable);
    if (!path) {
        fprintf(stderr, "No se pudo resolver la ruta del ejecutable RIF\n");
        return NULL;
    }
    const char *last = strrchr(path, '/');
    if (!last) {
        free(path);
        fprintf(stderr, "La ruta del ejecutable RIF no contiene un directorio\n");
        return NULL;
    }
    static const char suffix[] = "/directives/rifdir.h";
    size_t parent_length = (size_t)(last - path);
    char *header = malloc(parent_length + sizeof(suffix));
    if (header) {
        memcpy(header, path, parent_length);
        memcpy(header + parent_length, suffix, sizeof(suffix));
    } else fprintf(stderr, "Memoria insuficiente para la ruta de directivas RIF\n");
    free(path);
    return header;
#endif
}
