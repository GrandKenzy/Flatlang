#include "table_write.h"

/* Never edit shared FMEM strings, payloads or buckets. Allocate once per touched cell. */
static FlChangedCell *mutable_cell(FlContext *c, FlTable *t, size_t row, size_t col,
                                   size_t width, size_t length) {
    if (!t->changes) {
        if (t->columns.length > SIZE_MAX / sizeof(*t->changes))
            fl_fail(c, "SET: demasiadas columnas");
        t->changes = fl_alloc(c, t->columns.length * sizeof(*t->changes));
    }
    FlChangedColumn *column = &t->changes[col];
    if (!column->rows) {
        if (t->row_count > SIZE_MAX / sizeof(*column->rows)) fl_fail(c, "SET: demasiadas filas");
        column->rows = fl_alloc(c, t->row_count * sizeof(*column->rows));
    }
    if (!column->rows[row]) {
        FlChangedCell *cell = fl_alloc(c, sizeof(*cell));
        cell->bits.bits = width;
        cell->bits.capacity = width / 8 + (width % 8 != 0);
        cell->bits.data = fl_alloc(c, cell->bits.capacity);
        cell->text = fl_alloc(c, length + 1);
        column->rows[row] = cell;
    }
    column->dirty = true;
    return column->rows[row];
}

void fl_table_set(FlContext *c, FlTable *t, size_t row, size_t col, FlBits value) {
    if (!t->writable) fl_fail(c, "SET: tabla de solo lectura: %s", t->name);
    if (row >= t->row_count || col >= t->columns.length) fl_fail(c, "SET: celda fuera de rango");
    const char *original = fl_cell(t, row, col);
    FlText token = fl_text(original);
    if (!fl_literal_valid(token)) fl_fail(c, "SET: las palabras son de solo lectura");
    bool hex = token.length >= 2 && original[1] == 'x';
    if (hex && token.length - 2 > SIZE_MAX / 4) fl_fail(c, "SET: ancho demasiado grande");
    size_t width = hex ? (token.length - 2) * 4 : token.length;
    if (value.bits > width) fl_fail(c, "SET: %zu bits no caben en %zu bits", value.bits, width);
    const FlChangedCell *prior = fl_changed_cell(t, row, col);
    if (prior && prior->bits.data == value.data) return;
    FlChangedCell *cell = mutable_cell(c, t, row, col, width, token.length);
    size_t pad = width - value.bits;
    memset(cell->bits.data, 0, cell->bits.capacity);
    if (hex) memcpy(cell->text, "0x", 2);
    unsigned digit = 0;
    for (size_t i = 0; i < width; ++i) {
        unsigned bit = 0;
        if (i >= pad) {
            size_t j = i - pad;
            bit = (value.data[j / 8] >> (7 - j % 8)) & 1u;
        }
        cell->bits.data[i / 8] |= (uint8_t)(bit << (7 - i % 8));
        if (!hex) cell->text[i] = (char)('0' + bit);
        else {
            digit = (digit << 1) | bit;
            if (i % 4 == 3) {
                cell->text[2 + i / 4] = "0123456789ABCDEF"[digit];
                digit = 0;
            }
        }
    }
}
