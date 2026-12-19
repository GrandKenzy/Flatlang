#include "fmem_format.h"

static void strings(FlContext *c, const FlPackage *p) {
    for (size_t sid = 0; sid < p->string_count; ++sid) {
        const uint8_t *r = fl_mem_record(c, p, sid);
        uint64_t offset = fl_mem_u64(r), length = fl_mem_u64(r + 8);
        uint64_t binary = fl_mem_u64(r + 16), count = fl_mem_u64(r + 24);
        if (!length || length == UINT64_MAX) fl_fail(c, "FMEM: cadena vacía o demasiado larga");
        const uint8_t *text = fl_mem_span(c, p, offset, length + 1, 1);
        size_t n = (size_t)length;
        if (text[n] || memchr(text, 0, n)) fl_fail(c, "FMEM: cadena inválida");
        FlText token = {(const char *)text, n};
        bool literal = fl_literal_valid(token);
        if (!literal && !fl_name(token)) fl_fail(c, "FMEM: celda inválida");
        if (!literal) {
            if (count != FM_MISSING || binary) fl_fail(c, "FMEM: palabra con payload binario");
            continue;
        }
        bool hex = n >= 2 && text[1] == 'x';
        if (hex && n - 2 > SIZE_MAX / 4) fl_fail(c, "FMEM: literal demasiado grande");
        size_t expected = hex ? (n - 2) * 4 : n;
        if (count != expected) fl_fail(c, "FMEM: ancho binario inválido");
        const uint8_t *bits = fl_mem_span(c, p, binary, count / 8 + (count % 8 != 0), 1);
        for (size_t i = 0; i < expected; ++i) {
            unsigned value;
            if (hex) {
                unsigned char ch = text[2 + i / 4];
                unsigned digit = ch <= '9' ? ch - (unsigned)'0' :
                    ch <= 'F' ? ch - (unsigned)'A' + 10u : ch - (unsigned)'a' + 10u;
                value = (digit >> (3 - i % 4)) & 1u;
            } else value = text[i] == '1';
            if (((bits[i / 8] >> (7 - i % 8)) & 1u) != value)
                fl_fail(c, "FMEM: payload binario no coincide con su texto");
        }
        if (expected % 8 && (bits[expected / 8] & ((1u << (8 - expected % 8)) - 1)))
            fl_fail(c, "FMEM: relleno binario no nulo");
    }
}

static void indexes(FlContext *c, const FlTable *t) {
    const FlPackage *p = t->package;
    for (size_t col = 0; col < t->columns.length; ++col) {
        const uint8_t *spec = t->packed_indexes + col * FM_INDEX;
        uint64_t count = fl_mem_u64(spec + 8);
        const uint8_t *buckets = fl_mem_span(c, p, fl_mem_u64(spec), count, 8);
        size_t capacity = (size_t)count;
        if ((!t->row_count && capacity) ||
            (t->row_count && (capacity < 8 || (capacity & (capacity - 1)))))
            fl_fail(c, "FMEM: capacidad de índice inválida");
        size_t occupied = 0;
        for (size_t slot = 0; slot < capacity; ++slot) {
            uint64_t row = fl_mem_u64(buckets + slot * 8);
            if (row != FM_MISSING) {
                if (row >= t->row_count) fl_fail(c, "FMEM: fila de índice inválida");
                occupied++;
            }
        }
        if (capacity && occupied >= capacity) fl_fail(c, "FMEM: índice lleno");
        for (size_t slot = 0; slot < capacity; ++slot) {
            uint64_t row = fl_mem_u64(buckets + slot * 8);
            if (row != FM_MISSING && fl_mem_match(t, col, fl_cell(t, (size_t)row, col)) != row)
                fl_fail(c, "FMEM: índice duplicado o inalcanzable");
        }
        for (size_t row = 0; row < t->row_count; ++row) {
            size_t found = fl_mem_match(t, col, fl_cell(t, row, col));
            if (found == FL_NONE || found > row)
                fl_fail(c, "FMEM: índice incompleto o no conserva la primera fila");
        }
    }
}

void fl_read_package(FlContext *c, FlSource source) {
    const uint8_t *bytes = (const uint8_t *)source.text;
    if (source.length < FM_HEADER || memcmp(bytes, "FLMEM\0\r\n", 8) ||
        fl_mem_u64(bytes + 16) != source.length ||
        fl_mem_u64(bytes + 56))
        fl_fail(c, "FMEM: cabecera, versión o tamaño inválido");
    uint64_t version = fl_mem_u64(bytes + 8);
    if (version != 1 && version != 2) fl_fail(c, "FMEM: versión o flags no admitidos");
    size_t stride = version == 2 ? FM_TABLE_V2 : FM_TABLE;
    bool any_writable = false;
    FlPackage *p = fl_alloc(c, sizeof(*p));
    p->bytes = bytes; p->length = source.length;
    p->table_count = fl_mem_size(c, fl_mem_u64(bytes + 24));
    p->string_count = fl_mem_size(c, fl_mem_u64(bytes + 32));
    if (fl_mem_u64(bytes + 40) != FM_HEADER ||
        p->string_count > (p->length - FM_HEADER) / FM_STRING)
        fl_fail(c, "FMEM: directorio de cadenas inválido");
    p->strings = FM_HEADER;
    p->tables = FM_HEADER + p->string_count * FM_STRING;
    if (fl_mem_u64(bytes + 48) != p->tables || p->table_count > (p->length - p->tables) / stride)
        fl_fail(c, "FMEM: directorio de tablas inválido");
    p->data_start = p->tables + p->table_count * stride;
    strings(c, p);
    for (size_t id = 0; id < p->table_count; ++id) {
        const uint8_t *r = bytes + p->tables + id * stride;
        uint64_t name = fl_mem_u64(r);
        fl_mem_record(c, p, name);
        FlTable t = {0};
        if (version == 2) {
            uint64_t flags = fl_mem_u64(r + 48);
            if (flags & ~FM_WRITABLE) fl_fail(c, "FMEM: flags de tabla no admitidos");
            t.writable = (flags & FM_WRITABLE) != 0;
            any_writable |= t.writable;
        }
        t.package = p;
        t.name = fl_mem_text(p, name);
        t.columns.length = fl_mem_size(c, fl_mem_u64(r + 8));
        t.row_count = fl_mem_size(c, fl_mem_u64(r + 16));
        if (!fl_name(fl_text(t.name)) || !t.columns.length ||
            t.row_count > SIZE_MAX / t.columns.length)
            fl_fail(c, "FMEM: tabla o columnas inválidas");
        t.cells.length = t.row_count * t.columns.length;
        t.packed_columns = fl_mem_span(c, p, fl_mem_u64(r + 24), t.columns.length, 8);
        t.packed_cells = fl_mem_span(c, p, fl_mem_u64(r + 32), t.cells.length, 8);
        t.packed_indexes = fl_mem_span(c, p, fl_mem_u64(r + 40), t.columns.length, FM_INDEX);
        FlIndex names = {0};
        for (size_t col = 0; col < t.columns.length; ++col) {
            uint64_t sid = fl_mem_u64(t.packed_columns + col * 8);
            fl_mem_record(c, p, sid);
            const char *text = fl_mem_text(p, sid);
            if (!fl_name(fl_text(text)) || fl_index_find(&names, text) != FL_NONE)
                fl_fail(c, "FMEM: columnas inválidas o repetidas");
            fl_index_insert(c, &names, text, col);
        }
        for (size_t i = 0; i < t.cells.length; ++i)
            fl_mem_record(c, p, fl_mem_u64(t.packed_cells + i * 8));
        indexes(c, &t);
        if (fl_index_find(&c->table_names, t.name) != FL_NONE)
            fl_fail(c, "tabla repetida: %s", t.name);
        fl_index_insert(c, &c->table_names, t.name, c->tables.length);
        fl_vector_push(c, &c->tables, &t);
    }
    if (version == 2 && !any_writable) fl_fail(c, "FMEM: V2 sin tablas mutables");
}
