#include "internal.h"
#include "fmem_format.h"
#include "table_write.h"

size_t fl_column(FlContext *c, const FlTable *table, const char *name) {
    for (size_t i = 0; i < table->columns.length; ++i)
        if (!strcmp(fl_column_name(table, i), name)) return i;
    fl_fail(c, "columna no definida en %s: %s", table->name, name);
}

const char *fl_cell(const FlTable *table, size_t row, size_t column) {
    const FlChangedCell *cell = fl_changed_cell(table, row, column);
    if (cell) return cell->text;
    if (table->package)
        return fl_mem_text(table->package, fl_mem_u64(table->packed_cells + (row * table->columns.length + column) * 8));
    return FL_AT(const char *, table->cells, row * table->columns.length + column);
}

const char *fl_column_name(const FlTable *table, size_t column) {
    return table->package ? fl_mem_text(table->package, fl_mem_u64(table->packed_columns + column * 8)) :
        FL_AT(const char *, table->columns, column);
}

FlBits fl_table_pattern(FlContext *c, const FlTable *t, size_t row, size_t column, const char *operation) {
    const FlChangedCell *cell = fl_changed_cell(t, row, column);
    if (cell) return cell->bits;
    if (t->package) {
        uint64_t sid = fl_mem_u64(t->packed_cells + (row * t->columns.length + column) * 8);
        const uint8_t *record = fl_mem_record(c, t->package, sid);
        uint64_t count = fl_mem_u64(record + 24);
        if (count == FM_MISSING) fl_fail(c, "%s requiere bits o hexadecimal", operation);
        size_t bits = (size_t)count;
        return (FlBits){(uint8_t *)t->package->bytes + (size_t)fl_mem_u64(record + 16),
                        bits, bits / 8 + (bits % 8 != 0)};
    }
    FlText value = fl_text(fl_cell(t, row, column));
    if (!fl_literal_valid(value)) fl_fail(c, "%s requiere bits o hexadecimal", operation);
    return fl_literal(c, value);
}

size_t fl_table_match(FlContext *c, FlTable *table, size_t column, const char *value) {
    FlChangedColumn *change = table->changes ? &table->changes[column] : NULL;
    FlIndex *index;
    if (change && change->rows) {
        index = &change->index;
        if (!change->dirty) return fl_index_find(index, value);
        /* Reuse the buckets and restore first-match semantics in row order. */
        for (size_t i = 0; i < index->capacity; ++i) index->values[i] = FL_NONE;
        index->count = 0;
        change->dirty = false;
    } else {
        if (table->package) return fl_mem_match(table, column, value);
        index = &table->indexes[column];
    }
    if (!index->count) {
        size_t rows = table->row_count;
        for (size_t i = 0; i < rows; ++i) fl_index_insert(c, index, fl_cell(table, i, column), i);
    }
    return fl_index_find(index, value);
}

/* Called by the ORCH reader while a table is open. */
void fl_table_row(FlContext *c, FlTable *table, FlText line) {
    if (line.length < 2 || line.data[0] != '|' || line.data[line.length - 1] != '|')
        fl_fail(c, "se esperaba una fila delimitada por |");
    FlVector cells = {0};
    fl_vector_init(&cells, sizeof(FlText));
    size_t start = 1;
    for (size_t i = 1; i < line.length; ++i) {
        if (line.data[i] == '|') {
            FlText cell = fl_trim(fl_slice(line, start, i - start));
            if (!cell.length) fl_fail(c, "las celdas de tabla no pueden estar vacías");
            fl_vector_push(c, &cells, &cell);
            start = i + 1;
        }
    }
    if (!table->columns.length) {
        FlIndex names = {0};
        for (size_t i = 0; i < cells.length; ++i) {
            FlText cell = FL_AT(FlText, cells, i);
            if (!fl_name(cell)) fl_fail(c, "encabezado con nombre de columna inválido");
            const char *name = fl_name_string(c, cell);
            if (fl_index_find(&names, name) != FL_NONE) fl_fail(c, "nombres de columna repetidos");
            fl_index_insert(c, &names, name, i);
            fl_vector_push(c, &table->columns, &name);
        }
        table->indexes = fl_alloc(c, table->columns.length * sizeof(FlIndex));
    } else {
        if (cells.length != table->columns.length)
            fl_fail(c, "la fila tiene %zu celdas; se esperaban %zu", cells.length, table->columns.length);
        for (size_t i = 0; i < cells.length; ++i) {
            FlText cell = FL_AT(FlText, cells, i);
            if (!fl_name(cell) && !fl_literal_valid(cell))
                fl_fail(c, "los datos deben ser bits, hexadecimales o palabras sin comillas");
            const char *value = fl_name_string(c, cell);
            fl_vector_push(c, &table->cells, &value);
        }
        table->row_count++;
    }
}
