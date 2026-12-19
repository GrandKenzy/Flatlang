#include "internal.h"
#include <errno.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>
#include <wchar.h>

static wchar_t *wide(FlContext *c, const char *text) {
    int length = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, NULL, 0);
    if (!length) fl_fail(c, "ruta UTF-8 inválida");
    wchar_t *result = fl_alloc(c, (size_t)length * sizeof(wchar_t));
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, result, length))
        fl_fail(c, "ruta UTF-8 inválida");
    return result;
}

static const char *utf8(FlContext *c, const wchar_t *text) {
    int length = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, -1, NULL, 0, NULL, NULL);
    if (!length) fl_fail(c, "ruta Unicode inválida");
    char *result = fl_alloc(c, (size_t)length);
    WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, -1, result, length, NULL, NULL);
    return result;
}

const char *fl_path_absolute(FlContext *c, const char *path) {
    wchar_t *input = wide(c, path);
    DWORD count = GetFullPathNameW(input, 0, NULL, NULL);
    if (!count) fl_fail(c, "ruta inválida: %s", path);
    wchar_t *absolute = fl_alloc(c, ((size_t)count + 1) * sizeof(wchar_t));
    DWORD actual = GetFullPathNameW(input, count + 1, absolute, NULL);
    if (!actual || actual > count) fl_fail(c, "ruta inválida: %s", path);
    HANDLE file = CreateFileW(absolute, 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                              NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (file != INVALID_HANDLE_VALUE) {
        wchar_t canonical[32768];
        DWORD length = GetFinalPathNameByHandleW(file, canonical, 32768, FILE_NAME_NORMALIZED);
        CloseHandle(file);
        if (length && length < 32768) {
            if (!wcsncmp(canonical, L"\\\\?\\UNC\\", 8))
                return fl_format(c, "\\\\%s", utf8(c, canonical + 8));
            if (!wcsncmp(canonical, L"\\\\?\\", 4)) return utf8(c, canonical + 4);
            return utf8(c, canonical);
        }
    }
    return utf8(c, absolute);
}

bool fl_path_equal(const char *a, const char *b) { return _stricmp(a, b) == 0; }
static FILE *open_file(FlContext *c, const char *path, const wchar_t *mode) {
    return _wfopen(wide(c, path), mode);
}

bool fl_file_write(const char *path, const uint8_t *data, size_t length) {
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, NULL, 0);
    if (!n) return false;
    wchar_t *text = malloc((size_t)n * sizeof(wchar_t));
    if (!text) return false;
    MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, text, n);
    FILE *file = _wfopen(text, L"wb");
    free(text);
    if (!file) return false;
    bool ok = !length || fwrite(data, 1, length, file) == length;
    if (fclose(file)) ok = false;
    return ok;
}

char **fl_arguments(int *argc, char **argv) {
    (void)argv;
    int count = 0;
    wchar_t **args = CommandLineToArgvW(GetCommandLineW(), &count);
    if (!args) return NULL;
    char **result = calloc((size_t)count + 1, sizeof(char *));
    if (!result) { LocalFree(args); return NULL; }
    for (int i = 0; i < count; ++i) {
        int length = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, args[i], -1, NULL, 0, NULL, NULL);
        if (!length || !(result[i] = malloc((size_t)length))) {
            fl_arguments_free(count, result); LocalFree(args); return NULL;
        }
        WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, args[i], -1, result[i], length, NULL, NULL);
    }
    LocalFree(args);
    *argc = count;
    return result;
}
void fl_arguments_free(int argc, char **argv) {
    if (argv) { for (int i = 0; i < argc; ++i) free(argv[i]); free(argv); }
}

#else
#include <unistd.h>

const char *fl_path_absolute(FlContext *c, const char *path) {
    char *resolved = realpath(path, NULL);
    if (resolved) return fl_adopt(c, resolved);
    const char *combined = path;
    if (path[0] != '/') {
        char cwd[4096];
        if (!getcwd(cwd, sizeof(cwd))) fl_fail(c, "no se pudo leer el directorio actual");
        combined = fl_format(c, "%s/%s", cwd, path);
    }
    FlVector pieces = {0};
    fl_vector_init(&pieces, sizeof(FlText));
    FlText text = fl_text(combined);
    size_t start = 0;
    for (size_t i = 0; i <= text.length; ++i) {
        if (i < text.length && text.data[i] != '/') continue;
        FlText part = fl_slice(text, start, i - start);
        if (fl_equal(part, "..")) { if (pieces.length) pieces.length--; }
        else if (part.length && !fl_equal(part, ".")) fl_vector_push(c, &pieces, &part);
        start = i + 1;
    }
    char *result = fl_alloc(c, text.length + 2);
    size_t used = 0;
    for (size_t i = 0; i < pieces.length; ++i) {
        FlText part = FL_AT(FlText, pieces, i);
        result[used++] = '/'; memcpy(result + used, part.data, part.length); used += part.length;
    }
    if (!used) result[used++] = '/';
    result[used] = 0;
    return result;
}
bool fl_path_equal(const char *a, const char *b) { return !strcmp(a, b); }
static FILE *open_file(FlContext *c, const char *path, const char *mode) {
    (void)c; return fopen(path, mode);
}
bool fl_file_write(const char *path, const uint8_t *data, size_t length) {
    FILE *file = fopen(path, "wb");
    if (!file) return false;
    bool ok = !length || fwrite(data, 1, length, file) == length;
    if (fclose(file)) ok = false;
    return ok;
}
char **fl_arguments(int *argc, char **argv) { (void)argc; return argv; }
void fl_arguments_free(int argc, char **argv) { (void)argc; (void)argv; }
#endif

bool fl_file_touch(FlContext *c, const char *path) {
#ifdef _WIN32
    FILE *file = open_file(c, path, L"ab");
#else
    FILE *file = open_file(c, path, "ab");
#endif
    if (!file) return false;
    return fclose(file) == 0;
}

const char *fl_path_parent(FlContext *c, const char *path) {
    const char *last = NULL;
    for (const char *at = path; *at; ++at) if (*at == '/' || *at == '\\') last = at;
    if (!last) return ".";
    size_t length = (size_t)(last - path);
    if (!length || (length == 2 && path[1] == ':')) length++;
    return fl_string(c, path, length);
}

const char *fl_path_join(FlContext *c, const char *parent, const char *path) {
    if (path[0] == '/' || path[0] == '\\' || (path[0] && path[1] == ':'))
        return fl_path_absolute(c, path);
    return fl_path_absolute(c, fl_format(c, "%s/%s", parent, path));
}

FlSource fl_file_read(FlContext *c, const char *path) {
#ifdef _WIN32
    FILE *file = open_file(c, path, L"rb");
#else
    FILE *file = open_file(c, path, "rb");
#endif
    if (!file) fl_fail(c, "no se pudo abrir %s", path);
    c->pending_file = file;
    FlVector bytes = {0};
    fl_vector_init(&bytes, sizeof(char));
    char chunk[16384];
    size_t count;
    while ((count = fread(chunk, 1, sizeof(chunk), file)) != 0)
        for (size_t i = 0; i < count; ++i) fl_vector_push(c, &bytes, &chunk[i]);
    bool failed = ferror(file) != 0;
    fclose(file); c->pending_file = NULL;
    if (failed) fl_fail(c, "no se pudo leer %s", path);
    size_t length = bytes.length;
    char zero = 0;
    fl_vector_push(c, &bytes, &zero);
    return (FlSource){bytes.items, length};
}

/* Packages are already compiled: one exact allocation, no geometric byte vector. */
FlSource fl_file_read_exact(FlContext *c, const char *path) {
#ifdef _WIN32
    FILE *file = open_file(c, path, L"rb");
#else
    FILE *file = open_file(c, path, "rb");
#endif
    if (!file) fl_fail(c, "no se pudo abrir %s", path);
    c->pending_file = file;
#ifdef _WIN32
    if (_fseeki64(file, 0, SEEK_END)) fl_fail(c, "no se pudo medir %s", path);
    int64_t measured = _ftelli64(file);
    if (measured < 0 || _fseeki64(file, 0, SEEK_SET)) fl_fail(c, "no se pudo medir %s", path);
#else
    if (fseeko(file, 0, SEEK_END)) fl_fail(c, "no se pudo medir %s", path);
    off_t measured = ftello(file);
    if (measured < 0 || fseeko(file, 0, SEEK_SET)) fl_fail(c, "no se pudo medir %s", path);
#endif
    if ((uint64_t)measured >= SIZE_MAX) fl_fail(c, "archivo demasiado grande: %s", path);
    size_t length = (size_t)measured;
    char *bytes = fl_alloc(c, length + 1);
    bool failed = (length && fread(bytes, 1, length, file) != length) || ferror(file);
    fclose(file); c->pending_file = NULL;
    if (failed) fl_fail(c, "no se pudo leer %s", path);
    return (FlSource){bytes, length};
}
