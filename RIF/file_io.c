#include "file_io.h"
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>

static wchar_t *wide_path(const char *path) {
    int count = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, NULL, 0);
    if (!count) return NULL;
    wchar_t *wide = malloc((size_t)count * sizeof(*wide));
    if (!wide) return NULL;
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, wide, count)) {
        free(wide);
        return NULL;
    }
    return wide;
}
#else
#include <sys/stat.h>
#endif

int rif_same_file(const char *first, const char *second) {
#ifdef _WIN32
    wchar_t *a = wide_path(first), *b = wide_path(second);
    if (!a || !b) { free(a); free(b); return -1; }
    DWORD share = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
    HANDLE fa = CreateFileW(a, 0, share, NULL, OPEN_EXISTING, 0, NULL);
    HANDLE fb = CreateFileW(b, 0, share, NULL, OPEN_EXISTING, 0, NULL);
    free(a);
    free(b);
    BY_HANDLE_FILE_INFORMATION ia, ib;
    int same = fa != INVALID_HANDLE_VALUE && fb != INVALID_HANDLE_VALUE &&
        GetFileInformationByHandle(fa, &ia) && GetFileInformationByHandle(fb, &ib) &&
        ia.dwVolumeSerialNumber == ib.dwVolumeSerialNumber &&
        ia.nFileIndexHigh == ib.nFileIndexHigh && ia.nFileIndexLow == ib.nFileIndexLow;
    if (fa != INVALID_HANDLE_VALUE) CloseHandle(fa);
    if (fb != INVALID_HANDLE_VALUE) CloseHandle(fb);
    return same;
#else
    struct stat a, b;
    return !stat(first, &a) && !stat(second, &b) && a.st_dev == b.st_dev && a.st_ino == b.st_ino;
#endif
}

FILE *rif_open_file(const char *path, const char *mode) {
#ifdef _WIN32
    wchar_t *wide = wide_path(path);
    if (!wide) return NULL;
    FILE *file = _wfopen(wide, !strcmp(mode, "rb") ? L"rb" : L"wb");
    free(wide);
    return file;
#else
    return fopen(path, mode);
#endif
}

char *rif_input_argument(const char *fallback) {
#ifdef _WIN32
    (void)fallback;
    int argc;
    wchar_t **argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (!argv) return NULL;
    char *input = NULL;
    if (argc == 2) {
        int count = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, argv[1], -1,
                                       NULL, 0, NULL, NULL);
        if (count) {
            input = malloc((size_t)count);
            if (input && !WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, argv[1], -1,
                                            input, count, NULL, NULL)) {
                free(input);
                input = NULL;
            }
        }
    }
    LocalFree(argv);
    return input;
#else
    size_t length = strlen(fallback);
    char *input = malloc(length + 1);
    if (input) memcpy(input, fallback, length + 1);
    return input;
#endif
}

int rif_read_file(const char *path, RifBuffer *buffer) {
    FILE *file = rif_open_file(path, "rb");
    if (!file) {
        fprintf(stderr, "No se pudo abrir: %s\n", path);
        return 1;
    }
    char chunk[16384];
    size_t count;
    int failed = 0;
    while ((count = fread(chunk, 1, sizeof(chunk), file)) != 0) {
        if (rif_buffer_append(buffer, chunk, count)) { failed = 1; break; }
    }
    if (ferror(file)) failed = 1;
    if (fclose(file)) failed = 1;
    if (failed) fprintf(stderr, "No se pudo leer: %s\n", path);
    return failed;
}

int rif_write_file(const char *path, const char *data, size_t length) {
    FILE *file = rif_open_file(path, "wb");
    if (!file) {
        fprintf(stderr, "No se pudo abrir para escritura: %s\n", path);
        return 1;
    }
    int failed = length && fwrite(data, 1, length, file) != length;
    if (fclose(file)) failed = 1;
    if (failed) fprintf(stderr, "No se pudo escribir: %s\n", path);
    return failed;
}
