#include "blocks.h"
#include <stdio.h>
#include <string.h>

typedef struct {
    const char *data;
    size_t length;
} Slice;

static int space(char ch) {
    return ch == ' ' || ch == '\t' || ch == '\v' || ch == '\f';
}

static Slice trim(Slice text) {
    while (text.length && space(text.data[0])) { text.data++; text.length--; }
    while (text.length && space(text.data[text.length - 1])) text.length--;
    return text;
}

static int equals(Slice text, const char *expected) {
    size_t length = strlen(expected);
    return text.length == length && !memcmp(text.data, expected, length);
}

static int identifier(Slice text) {
    if (!text.length) return 0;
    for (size_t i = 0; i < text.length; ++i) {
        char ch = text.data[i];
        int letter = (ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z') || ch == '_';
        if (!letter && !(i && ch >= '0' && ch <= '9')) return 0;
    }
    return 1;
}

static int append(RifBuffer *out, const char *text) {
    return rif_buffer_append(out, text, strlen(text));
}

static int error(const char *path, size_t line, const char *message) {
    fprintf(stderr, "%s:%zu: %s\n", path, line, message);
    return 1;
}

int rif_parse_blocks(const RifBuffer *source, const char *path, RifBuffer *tables) {
    size_t offset = 0, line_number = 0, opened_at = 0;
    if (source->length >= 3 && !memcmp(source->data, "\xEF\xBB\xBF", 3)) offset = 3;
    while (offset < source->length) {
        size_t start = offset;
        while (offset < source->length &&
               source->data[offset] != '\r' && source->data[offset] != '\n') offset++;
        Slice line = {source->data + start, offset - start};
        if (offset < source->length && source->data[offset++] == '\r' &&
            offset < source->length && source->data[offset] == '\n') offset++;
        line_number++;
        if (memchr(line.data, 0, line.length))
            return error(path, line_number, "caracter NUL en el archivo RIF");
        line = trim(line);
        if (!line.length) continue;
        if (equals(line, "@blockend")) {
            if (!opened_at) return error(path, line_number, "@blockend sin un bloque abierto");
            if (append(tables, "@END\n")) goto memory_error;
            opened_at = 0;
        } else if (line.length >= 6 && !memcmp(line.data, "@block", 6) &&
                   (line.length == 6 || space(line.data[6]))) {
            if (opened_at) return error(path, line_number, "no se permiten bloques anidados");
            Slice name = trim((Slice){line.data + 6, line.length - 6});
            if (!name.length || name.data[name.length - 1] != ':')
                return error(path, line_number, "se esperaba @block nombre:");
            name.length--;
            if (!identifier(name))
                return error(path, line_number, "nombre de bloque invalido");
            if (append(tables, "@TABLE ") ||
                rif_buffer_append(tables, name.data, name.length) ||
                append(tables, "\n| dato | valor |\n")) goto memory_error;
            opened_at = line_number;
        } else {
            if (!opened_at) return error(path, line_number, "se esperaba @block nombre:");
            size_t split = 0;
            while (split < line.length && !space(line.data[split])) split++;
            Slice key = {line.data, split};
            Slice value = trim((Slice){line.data + split, line.length - split});
            if (!value.length)
                return error(path, line_number, "se esperaban dos campos: dato valor");
            for (size_t i = 0; i < value.length; ++i)
                if (space(value.data[i]))
                    return error(path, line_number, "se esperaban dos campos: dato valor");
            if (append(tables, "| ") || rif_buffer_append(tables, key.data, key.length) ||
                append(tables, " | ") || rif_buffer_append(tables, value.data, value.length) ||
                append(tables, " |\n")) goto memory_error;
        }
    }
    if (opened_at) return error(path, opened_at, "falta @blockend para este bloque");
    if (append(tables, "@DTABLE Sintaxis\n| nombre | id |\n| default | 00000000 |\n@END\n"))
        goto memory_error;
    return 0;

memory_error:
    return error(path, line_number, "memoria insuficiente");
}
