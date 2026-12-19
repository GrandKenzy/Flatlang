#include "internal.h"

size_t fl_width(FlContext *c, FlText token, bool immediate) {
    size_t width;
    if (fl_equal(token, "NLL")) width = 0;
    else if (fl_name(token)) {
        size_t id = fl_index_find(&c->definition_names, fl_name_string(c, token));
        if (id == FL_NONE) fl_fail(c, "ancho no definido: %.*s", (int)token.length, token.data);
        width = FL_AT(FlDefinition, c->definitions, id).bits.bits;
    } else width = fl_literal(c, token).bits;
    if (!width) fl_fail(c, "un ancho requiere al menos un bit");
    if (immediate && (width < 8 || (width & (width - 1))))
        fl_fail(c, "IMM requiere un ancho de 8/16/32/64… bits; recibió %zu", width);
    return width;
}

FlBits fl_operand(FlContext *c, FlText token) {
    if (fl_name(token)) {
        const char *name = fl_name_string(c, token);
        size_t id = fl_index_find(&c->definition_names, name);
        if (id != FL_NONE) return FL_AT(FlDefinition, c->definitions, id).bits;
        id = fl_index_find(&c->data_names, name);
        if (id != FL_NONE) return FL_AT(FlData, c->data, id).bits;
        fl_fail(c, "etiqueta no definida: %s", name);
    }
    return fl_literal(c, token);
}

FlBits fl_initial_value(FlContext *c, FlText token, size_t width, size_t *natural) {
    FlBits bits = {0};
    if (token.length >= 2 && token.data[0] == 'b' && token.data[1] == '"') {
        if (token.length < 3 || token.data[token.length - 1] != '"')
            fl_fail(c, "literal de bits sin cierre");
        bits = fl_literal(c, fl_slice(token, 2, token.length - 3));
        if (bits.bits != width) fl_fail(c, "el valor tiene %zu bits; se reservaron %zu", bits.bits, width);
        *natural = bits.bits;
        return bits;
    }
    if (token.length && token.data[0] == '"') {
        size_t offset = 1;
        while (offset < token.length) {
            uint32_t ch;
            if (!fl_utf8_next(token, &offset, &ch)) fl_fail(c, "string UTF-8 inválido");
            if (ch == '"') {
                if (offset != token.length) fl_fail(c, "texto después del string");
                *natural = bits.bits;
                if (bits.bits > width) fl_fail(c, "string de %zu bits no cabe en %zu bits", bits.bits, width);
                while (bits.bits < width) fl_bit(c, &bits, 0);
                return bits;
            }
            if (ch == '\\') {
                if (!fl_utf8_next(token, &offset, &ch) || (ch != '"' && ch != '\\'))
                    fl_fail(c, "escape de string no admitido");
            }
            if (ch > 255) fl_fail(c, "carácter fuera de Latin-1");
            fl_byte(c, &bits, (uint8_t)ch);
        }
        fl_fail(c, "string sin cierre");
    }
    FlNumber value = fl_number(c, token, 10);
    if (!value.natural_bits) fl_fail(c, "valor de DATA no admitido");
    *natural = value.natural_bits;
    if (*natural > width) fl_fail(c, "el número ocupa %zu bits; no cabe en %zu bits", *natural, width);
    return fl_number_bits(c, value, width);
}

const char *fl_message(FlContext *c, FlText token) {
    return fl_string_literal(c, token, "FERROR");
}

const char *fl_string_literal(FlContext *c, FlText token, const char *label) {
    token = fl_trim(token);
    if (!token.length || token.data[0] != '"') fl_fail(c, "se esperaba %s \"mensaje\"", label);
    FlVector chars = {0};
    fl_vector_init(&chars, sizeof(char));
    for (size_t i = 1; i < token.length; ++i) {
        char ch = token.data[i];
        if (ch == '"') {
            if (i + 1 != token.length) fl_fail(c, "texto después del mensaje de %s", label);
            return fl_string(c, chars.items, chars.length);
        }
        if (ch == '\\') {
            if (++i == token.length) fl_fail(c, "escape de %s sin cierre", label);
            ch = token.data[i];
            if (ch == 'n') ch = '\n';
            else if (ch == 'r') ch = '\r';
            else if (ch == 't') ch = '\t';
            else if (ch != '\\' && ch != '"') fl_fail(c, "escape de %s no admitido", label);
        }
        if (!ch) fl_fail(c, "el mensaje de %s no admite NUL", label);
        fl_vector_push(c, &chars, &ch);
    }
    fl_fail(c, "mensaje de %s sin cierre", label);
}
