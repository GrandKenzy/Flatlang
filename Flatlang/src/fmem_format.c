#include "fmem_format.h"

uint64_t fl_mem_u64(const uint8_t *p) {
    uint64_t result = 0;
    for (unsigned i = 0; i < 8; ++i) result |= (uint64_t)p[i] << (i * 8);
    return result;
}

void fl_mem_put(uint8_t *p, uint64_t value) {
    for (unsigned i = 0; i < 8; ++i) p[i] = (uint8_t)(value >> (i * 8));
}

size_t fl_mem_size(FlContext *c, uint64_t value) {
    if (value > SIZE_MAX) fl_fail(c, "FMEM: tamaño no representable");
    return (size_t)value;
}

const uint8_t *fl_mem_span(FlContext *c, const FlPackage *p, uint64_t offset, uint64_t count, size_t width) {
    if (offset < p->data_start || offset > p->length || count > (p->length - offset) / width)
        fl_fail(c, "FMEM: offset o longitud fuera del archivo");
    return p->bytes + (size_t)offset;
}

const uint8_t *fl_mem_record(FlContext *c, const FlPackage *p, uint64_t sid) {
    if (sid >= p->string_count) fl_fail(c, "FMEM: referencia de celda inválida");
    return p->bytes + p->strings + (size_t)sid * FM_STRING;
}

const char *fl_mem_text(const FlPackage *p, uint64_t sid) {
    const uint8_t *record = p->bytes + p->strings + (size_t)sid * FM_STRING;
    return (const char *)(p->bytes + (size_t)fl_mem_u64(record));
}

size_t fl_mem_match(const FlTable *t, size_t column, const char *key) {
    const uint8_t *spec = t->packed_indexes + column * FM_INDEX;
    size_t offset = (size_t)fl_mem_u64(spec), capacity = (size_t)fl_mem_u64(spec + 8);
    if (!capacity) return FL_NONE;
    uint32_t hash = UINT32_C(2166136261);
    for (const unsigned char *s = (const unsigned char *)key; *s; ++s)
        hash = (hash ^ *s) * UINT32_C(16777619);
    size_t slot = hash & (capacity - 1);
    for (size_t i = 0; i < capacity; ++i) {
        uint64_t row = fl_mem_u64(t->package->bytes + offset + slot * 8);
        if (row == FM_MISSING) return FL_NONE;
        if (!strcmp(fl_cell(t, (size_t)row, column), key)) return (size_t)row;
        slot = (slot + 1) & (capacity - 1);
    }
    return FL_NONE;
}
