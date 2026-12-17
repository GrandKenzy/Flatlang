#include "internal.h"

FlNumber fl_number(FlContext *c, FlText t, unsigned base) {
    size_t first = 0;
    if (!base) {
        base = 10;
        if (t.length >= 2 && t.data[0] == '0') {
            if (t.data[1] == 'x') { base = 16; first = 2; }
            else if (t.data[1] == 'b') { base = 2; first = 2; }
        }
    }
    if (first == t.length) return (FlNumber){0};
    FlVector bytes = {0};
    fl_vector_init(&bytes, sizeof(uint8_t));
    uint8_t zero = 0;
    fl_vector_push(c, &bytes, &zero);
    for (size_t i = first; i < t.length; ++i) {
        unsigned char ch = (unsigned char)t.data[i];
        unsigned digit;
        if (ch >= '0' && ch <= '9') digit = ch - '0';
        else if (ch >= 'a' && ch <= 'f') digit = ch - 'a' + 10u;
        else if (ch >= 'A' && ch <= 'F') digit = ch - 'A' + 10u;
        else return (FlNumber){0};
        if (digit >= base) return (FlNumber){0};
        unsigned carry = digit;
        for (size_t j = 0; j < bytes.length; ++j) {
            unsigned value = FL_AT(uint8_t, bytes, j) * base + carry;
            FL_AT(uint8_t, bytes, j) = (uint8_t)(value & 255u);
            carry = value >> 8;
        }
        if (carry) {
            uint8_t value = (uint8_t)carry;
            fl_vector_push(c, &bytes, &value);
        }
    }
    size_t width = 1;
    while (width < bytes.length) {
        if (width > SIZE_MAX / 16) fl_fail(c, "número demasiado grande");
        width *= 2;
    }
    return (FlNumber){bytes.items, bytes.length, width * 8};
}

FlBits fl_number_bits(FlContext *c, FlNumber value, size_t width) {
    if (!value.natural_bits || value.natural_bits > width)
        fl_fail(c, "el número requiere un ancho suficiente");
    FlBits bits = {0};
    for (size_t i = width; i > 0; --i) {
        size_t at = i - 1, byte = at >> 3;
        unsigned bit = byte < value.length ? (value.data[byte] >> (at & 7u)) & 1u : 0;
        fl_bit(c, &bits, bit);
    }
    return bits;
}
