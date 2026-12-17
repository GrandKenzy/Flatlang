#include "internal.h"

static void reserve(FlContext *c, FlBits *bits, size_t required) {
    if (required <= bits->capacity) return;
    size_t capacity = bits->capacity ? bits->capacity : 16;
    while (capacity < required) {
        if (capacity > SIZE_MAX / 2) { capacity = required; break; }
        capacity *= 2;
    }
    uint8_t *data = fl_alloc(c, capacity);
    size_t used = bits->bits / 8 + (bits->bits % 8 != 0);
    if (used) memcpy(data, bits->data, used);
    bits->data = data;
    bits->capacity = capacity;
}

void fl_bit(FlContext *c, FlBits *bits, unsigned value) {
    if (bits->bits == SIZE_MAX) fl_fail(c, "buffer demasiado grande");
    size_t byte = bits->bits >> 3;
    reserve(c, bits, byte + 1);
    uint8_t mask = (uint8_t)(1u << (7u - (bits->bits & 7u)));
    bits->data[byte] = (uint8_t)((bits->data[byte] & (uint8_t)~mask) | (value ? mask : 0));
    bits->bits++;
}

void fl_byte(FlContext *c, FlBits *bits, uint8_t value) {
    for (unsigned shift = 8; shift > 0; --shift) fl_bit(c, bits, (value >> (shift - 1)) & 1u);
}

void fl_append(FlContext *c, FlBits *bits, const FlBits *pattern) {
    size_t length = pattern->bits;
    const uint8_t *data = pattern->data;
    for (size_t i = 0; i < length; ++i)
        fl_bit(c, bits, (data[i >> 3] >> (7u - (i & 7u))) & 1u);
}

void fl_ordered(FlContext *c, FlBits *bits, const FlBits *p, int order) {
    if (order == ORDER_RAW) { fl_append(c, bits, p); return; }
    if (p->bits & 7u) fl_fail(c, "LE/BE requiere bytes completos; recibió %zu bits", p->bits);
    if (order == ORDER_BE) fl_append(c, bits, p);
    else if (order == ORDER_LE) {
        for (size_t i = p->bits / 8; i > 0; --i) fl_byte(c, bits, p->data[i - 1]);
    } else fl_fail(c, "orden de bytes desconocido");
}

static int hex_digit(unsigned char ch) {
    if (ch >= '0' && ch <= '9') return ch - '0';
    if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
    if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
    return -1;
}

bool fl_literal_valid(FlText t) {
    if (!t.length) return false;
    if (t.length >= 2 && t.data[0] == '0' && t.data[1] == 'x') {
        if (t.length == 2) return false;
        for (size_t i = 2; i < t.length; ++i) if (hex_digit((unsigned char)t.data[i]) < 0) return false;
    } else {
        for (size_t i = 0; i < t.length; ++i) if (t.data[i] != '0' && t.data[i] != '1') return false;
    }
    return true;
}

FlBits fl_literal(FlContext *c, FlText t) {
    if (!fl_literal_valid(t)) fl_fail(c, "bits o hexadecimal inválidos");
    FlBits bits = {0};
    if (t.length >= 2 && t.data[1] == 'x') {
        for (size_t i = 2; i < t.length; ++i) {
            unsigned digit = (unsigned)hex_digit((unsigned char)t.data[i]);
            for (unsigned shift = 4; shift > 0; --shift) fl_bit(c, &bits, (digit >> (shift - 1)) & 1u);
        }
    } else for (size_t i = 0; i < t.length; ++i) fl_bit(c, &bits, t.data[i] == '1');
    return bits;
}

void fl_replace(FlContext *c, FlBits *out, size_t start, const FlReplace *spec, const FlBits *p) {
    if (p->bits != spec->width)
        fl_fail(c, "REPLACE espera %zu bits; recibió %zu", spec->width, p->bits);
    size_t available = out->bits - start;
    if (spec->width > available || spec->offset > available - spec->width)
        fl_fail(c, "REPLACE fuera de la instrucción actual; offset %llu, ancho %zu, emitidos %zu bits",
                (unsigned long long)spec->offset, spec->width, available);
    const uint8_t *data = p->data;
    if (data == out->data && p->bits) {
        size_t bytes = p->bits / 8 + (p->bits % 8 != 0);
        uint8_t *copy = fl_alloc(c, bytes);
        memcpy(copy, data, bytes);
        data = copy;
    }
    size_t offset = start + (size_t)spec->offset;
    for (size_t i = 0; i < p->bits; ++i) {
        unsigned bit = (data[i >> 3] >> (7u - (i & 7u))) & 1u;
        size_t target = offset + i;
        uint8_t mask = (uint8_t)(1u << (7u - (target & 7u)));
        out->data[target >> 3] = (uint8_t)((out->data[target >> 3] & (uint8_t)~mask) | (bit ? mask : 0));
    }
}
