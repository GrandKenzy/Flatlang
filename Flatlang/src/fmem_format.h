#ifndef FL_FMEM_FORMAT_H
#define FL_FMEM_FORMAT_H

#include "internal.h"

#define FM_HEADER 64u
#define FM_STRING 32u
#define FM_TABLE 48u
#define FM_TABLE_V2 56u
#define FM_WRITABLE UINT64_C(1)
#define FM_INDEX 16u
#define FM_MISSING UINT64_MAX

struct FlPackage {
    const uint8_t *bytes;
    size_t length, string_count, table_count, strings, tables, data_start;
};

uint64_t fl_mem_u64(const uint8_t *p);
void fl_mem_put(uint8_t *p, uint64_t value);
size_t fl_mem_size(FlContext *c, uint64_t value);
const uint8_t *fl_mem_span(FlContext *c, const FlPackage *p, uint64_t offset, uint64_t count, size_t width);
const uint8_t *fl_mem_record(FlContext *c, const FlPackage *p, uint64_t sid);
const char *fl_mem_text(const FlPackage *p, uint64_t sid);
size_t fl_mem_match(const FlTable *table, size_t column, const char *key);
void fl_read_package(FlContext *c, FlSource bytes);

#endif
