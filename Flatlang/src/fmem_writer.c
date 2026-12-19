#include "fmem_format.h"

typedef struct { uint8_t *data; size_t length, capacity; } Blob;
typedef struct { FlVector texts; FlIndex names; } Pool;

static size_t space(FlContext *c, Blob *b, size_t count) {
    if (count > SIZE_MAX - b->length) fl_fail(c, "FMEM: archivo demasiado grande");
    size_t end = b->length + count;
    if (end > b->capacity) {
        size_t capacity = b->capacity ? b->capacity : 4096;
        while (capacity < end) {
            if (capacity > SIZE_MAX / 2) { capacity = end; break; }
            capacity *= 2;
        }
        uint8_t *bytes = fl_alloc(c, capacity);
        if (b->length) memcpy(bytes, b->data, b->length);
        b->data = bytes; b->capacity = capacity;
    }
    size_t offset = b->length;
    b->length = end;
    return offset;
}

static void integer(FlContext *c, Blob *b, uint64_t value) {
    size_t offset = space(c, b, 8);
    fl_mem_put(b->data + offset, value);
}

static void intern(FlContext *c, Pool *p, const char *text) {
    if (fl_index_find(&p->names, text) != FL_NONE) return;
    fl_index_insert(c, &p->names, text, p->texts.length);
    fl_vector_push(c, &p->texts, &text);
}

void fl_write_package(FlContext *c) {
    Pool pool = {0};
    size_t stride = FM_TABLE;
    fl_vector_init(&pool.texts, sizeof(const char *));
    for (size_t i = 0; i < c->tables.length; ++i) {
        FlTable *t = &FL_AT(FlTable, c->tables, i);
        if (t->writable) stride = FM_TABLE_V2;
        intern(c, &pool, t->name);
        for (size_t col = 0; col < t->columns.length; ++col) intern(c, &pool, fl_column_name(t, col));
        for (size_t j = 0; j < t->cells.length; ++j) intern(c, &pool, FL_AT(const char *, t->cells, j));
    }
    if (pool.texts.length > (SIZE_MAX - FM_HEADER) / FM_STRING)
        fl_fail(c, "FMEM: demasiadas cadenas");
    size_t tables = FM_HEADER + pool.texts.length * FM_STRING;
    if (c->tables.length > (SIZE_MAX - tables) / stride) fl_fail(c, "FMEM: demasiadas tablas");
    Blob b = {0};
    space(c, &b, tables + c->tables.length * stride);
    for (size_t id = 0; id < c->tables.length; ++id) {
        FlTable *t = &FL_AT(FlTable, c->tables, id);
        size_t cols = t->columns.length, rows = t->row_count;
        size_t columns = b.length;
        for (size_t col = 0; col < cols; ++col)
            integer(c, &b, fl_index_find(&pool.names, fl_column_name(t, col)));
        size_t cells = b.length;
        for (size_t j = 0; j < t->cells.length; ++j)
            integer(c, &b, fl_index_find(&pool.names, FL_AT(const char *, t->cells, j)));
        if (cols > SIZE_MAX / FM_INDEX) fl_fail(c, "FMEM: demasiadas columnas");
        size_t index_specs = space(c, &b, cols * FM_INDEX);
        for (size_t col = 0; col < cols; ++col) {
            fl_table_match(c, t, col, "");
            FlIndex *index = &t->indexes[col];
            fl_mem_put(b.data + index_specs + col * FM_INDEX, b.length);
            fl_mem_put(b.data + index_specs + col * FM_INDEX + 8, index->capacity);
            for (size_t slot = 0; slot < index->capacity; ++slot)
                integer(c, &b, index->values[slot] == FL_NONE ? FM_MISSING : index->values[slot]);
        }
        uint8_t *record = b.data + tables + id * stride;
        fl_mem_put(record, fl_index_find(&pool.names, t->name));
        fl_mem_put(record + 8, cols); fl_mem_put(record + 16, rows);
        fl_mem_put(record + 24, columns); fl_mem_put(record + 32, cells);
        fl_mem_put(record + 40, index_specs);
        if (stride == FM_TABLE_V2) fl_mem_put(record + 48, t->writable ? FM_WRITABLE : 0);
    }
    for (size_t sid = 0; sid < pool.texts.length; ++sid) {
        const char *text = FL_AT(const char *, pool.texts, sid);
        size_t length = strlen(text), offset = space(c, &b, length + 1);
        memcpy(b.data + offset, text, length + 1);
        size_t binary = 0;
        uint64_t count = FM_MISSING;
        if (fl_literal_valid(fl_text(text))) {
            FlBits bits = fl_literal(c, fl_text(text));
            size_t bytes = bits.bits / 8 + (bits.bits % 8 != 0);
            binary = space(c, &b, bytes); count = bits.bits;
            memcpy(b.data + binary, bits.data, bytes);
        }
        uint8_t *r = b.data + FM_HEADER + sid * FM_STRING;
        fl_mem_put(r, offset); fl_mem_put(r + 8, length);
        fl_mem_put(r + 16, binary); fl_mem_put(r + 24, count);
    }
    memcpy(b.data, "FLMEM\0\r\n", 8);
    fl_mem_put(b.data + 8, stride == FM_TABLE_V2 ? 2 : 1);
    fl_mem_put(b.data + 16, b.length);
    fl_mem_put(b.data + 24, c->tables.length); fl_mem_put(b.data + 32, pool.texts.length);
    fl_mem_put(b.data + 40, FM_HEADER); fl_mem_put(b.data + 48, tables);
    if (b.length > SIZE_MAX / 8) fl_fail(c, "FMEM: archivo demasiado grande");
    c->binary = (FlBits){b.data, b.length * 8, b.capacity};
}
