#include "internal.h"

FlText fl_text(const char *s) { return (FlText){s, strlen(s)}; }
FlText fl_slice(FlText t, size_t start, size_t length) {
    return (FlText){t.data ? t.data + start : "", length};
}
bool fl_equal(FlText t, const char *s) {
    size_t n = strlen(s);
    return t.length == n && (!n || !memcmp(t.data, s, n));
}

bool fl_utf8_next(FlText text, size_t *offset, uint32_t *value) {
    size_t i = *offset;
    if (i >= text.length) return false;
    unsigned char first = (unsigned char)text.data[i++];
    uint32_t code;
    unsigned count;
    if (first < 0x80) { code = first; count = 0; }
    else if (first >= 0xC2 && first <= 0xDF) { code = first & 31u; count = 1; }
    else if (first >= 0xE0 && first <= 0xEF) { code = first & 15u; count = 2; }
    else if (first >= 0xF0 && first <= 0xF4) { code = first & 7u; count = 3; }
    else return false;
    if (count > text.length - i) return false;
    for (unsigned j = 0; j < count; ++j) {
        unsigned char ch = (unsigned char)text.data[i++];
        if ((ch & 0xC0) != 0x80) return false;
        code = (code << 6) | (ch & 63u);
    }
    if ((count == 1 && code < 0x80) || (count == 2 && code < 0x800) ||
        (count == 3 && code < 0x10000) || code > 0x10FFFF ||
        (code >= 0xD800 && code <= 0xDFFF)) return false;
    *offset = i;
    *value = code;
    return true;
}

void fl_utf8_validate(FlContext *c, FlText text) {
    size_t offset = 0;
    uint32_t value;
    while (offset < text.length) {
        size_t start = offset;
        if (!fl_utf8_next(text, &offset, &value))
            fl_fail(c, "UTF-8 inválido en el byte %zu", start);
    }
}

static bool space(uint32_t ch) {
    return (ch >= 9 && ch <= 13) || (ch >= 0x1C && ch <= 0x20) ||
        ch == 0x85 || ch == 0xA0 || ch == 0x1680 ||
        (ch >= 0x2000 && ch <= 0x200A) || ch == 0x2028 || ch == 0x2029 ||
        ch == 0x202F || ch == 0x205F || ch == 0x3000;
}

FlText fl_trim(FlText text) {
    size_t offset = 0, first = text.length, last = text.length;
    uint32_t ch;
    while (offset < text.length) {
        size_t start = offset;
        if (!fl_utf8_next(text, &offset, &ch)) break;
        if (!space(ch)) {
            if (first == text.length) first = start;
            last = offset;
        }
    }
    return fl_slice(text, first, last - first);
}

FlVector fl_tokens(FlContext *c, FlText text) {
    FlVector result = {0};
    fl_vector_init(&result, sizeof(FlText));
    size_t offset = 0, start = FL_NONE;
    uint32_t ch;
    while (offset < text.length) {
        size_t at = offset;
        if (!fl_utf8_next(text, &offset, &ch)) fl_fail(c, "UTF-8 inválido");
        if (space(ch)) {
            if (start != FL_NONE) {
                FlText token = fl_slice(text, start, at - start);
                fl_vector_push(c, &result, &token);
                start = FL_NONE;
            }
        } else if (start == FL_NONE) start = at;
    }
    if (start != FL_NONE) {
        FlText token = fl_slice(text, start, text.length - start);
        fl_vector_push(c, &result, &token);
    }
    return result;
}

bool fl_name(FlText text) {
    if (!text.length) return false;
    for (size_t i = 0; i < text.length; ++i) {
        unsigned char ch = (unsigned char)text.data[i];
        bool letter = (ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z') || ch == '_';
        if (!letter && !(i && ch >= '0' && ch <= '9')) return false;
    }
    return true;
}

const char *fl_name_string(FlContext *c, FlText text) {
    if (text.length && memchr(text.data, 0, text.length))
        fl_fail(c, "token con carácter NUL");
    return fl_string(c, text.data, text.length);
}

FlVector fl_lines(FlContext *c, FlSource source) {
    FlText all = {source.text ? source.text : "", source.length};
    fl_utf8_validate(c, all);
    FlVector lines = {0};
    fl_vector_init(&lines, sizeof(FlLine));
    size_t offset = 0, number = 0;
    while (offset < all.length) {
        size_t start = offset;
        while (offset < all.length && all.data[offset] != '\n' && all.data[offset] != '\r') offset++;
        FlText text = fl_slice(all, start, offset - start);
        if (offset < all.length && all.data[offset++] == '\r' &&
            offset < all.length && all.data[offset] == '\n') offset++;
        number++;
        bool quoted = false, escaped = false;
        for (size_t i = 0; i < text.length; ++i) {
            char ch = text.data[i];
            if (escaped) escaped = false;
            else if (quoted && ch == '\\') escaped = true;
            else if (ch == '"') quoted = !quoted;
            else if (ch == ';' && !quoted) { text.length = i; break; }
        }
        text = fl_trim(text);
        if (text.length) {
            FlLine line = {text, number};
            fl_vector_push(c, &lines, &line);
        }
    }
    return lines;
}
