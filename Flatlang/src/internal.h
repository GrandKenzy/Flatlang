#ifndef FL_INTERNAL_H
#define FL_INTERNAL_H

#include "flatlang.h"
#include <stdbool.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

#define FL_NONE SIZE_MAX
#define FL_AT(type, vector, i) (((type *)(vector).items)[(i)])

typedef struct FlMemory FlMemory;
typedef struct FlContext FlContext;
typedef struct FlPackage FlPackage;
typedef struct { void *items; size_t length, capacity, item_size; } FlVector;
typedef struct { const char *data; size_t length; } FlText;
typedef struct { FlText text; size_t number; } FlLine;
typedef struct { uint8_t *data; size_t bits, capacity; } FlBits;
typedef struct { uint8_t *data; size_t length, natural_bits; } FlNumber;
typedef struct {
    const char **keys;
    size_t *values;
    size_t count, capacity;
} FlIndex;
typedef struct { const char *name; FlBits bits; } FlDefinition;
typedef struct { const char *name; size_t width; } FlEmitter;
typedef struct FlChangedColumn FlChangedColumn;
typedef struct { const char *name; FlBits bits; size_t natural_bits; } FlData;
typedef struct {
    const char *name;
    FlVector columns; /* const char * */
    FlVector cells;   /* const char *, row major */
    FlIndex *indexes;
    const FlPackage *package;
    const uint8_t *packed_columns, *packed_cells, *packed_indexes;
    size_t row_count;
    bool writable;
    FlChangedColumn *changes;
} FlTable;

enum {
    OP_BITS = 1, OP_SLOT, OP_IF, OP_ELSE, OP_END, OP_BRANCH,
    OP_PUT, OP_IF_IMM, OP_PUT_IMM, OP_REPLACE, OP_POINT_JUMP, OP_FERROR,
    OP_SET, OP_SET_FIELD
};
enum { ORDER_RAW, ORDER_BE, ORDER_LE };
enum { CONTEXT_NONE, CONTEXT_TABLE, CONTEXT_IMM };
enum { SOURCE_PATTERN, SOURCE_TABLE, SOURCE_IMM };
typedef struct {
    int kind;
    size_t argument, column, target, line;
    const char *name;
    int order;
    bool consume;
} FlInstruction;
typedef struct { const char *name; size_t point; } FlChoice;
typedef struct { size_t first, count, depth; } FlSlot;
typedef struct {
    size_t width;
    uint64_t offset;
    int source_kind;
    size_t source;
    const char *name;
} FlReplace;
typedef struct {
    FlVector instructions, patterns, choices, slots, replacements, messages;
} FlProgram;
typedef struct {
    const char *name;
    size_t line;
    FlVector source;
    FlProgram program;
} FlBlock;
typedef struct {
    int kind;
    size_t table, row;
    FlBits value;
} FlSlotContext;

struct FlContext {
    jmp_buf abort;
    FlMemory *memory;
    FILE *pending_file;
    const char *phase;
    size_t line, code_line, orch_line;
    int status;
    const char *error;
    FlVector definitions, emitters, data, tables, rules, points;
    FlIndex definition_names, emitter_names, data_names, table_names, rule_names, point_names;
    FlBits pushed, code, binary;
    const char *inputs[5];
    const char *base_directory;
    FlVector dependencies; /* const char *; packages and table-only sources */
    bool tables_only;
    FlIndex directive_prefixes;
    FlVector directive_states;
};

void *fl_alloc(FlContext *c, size_t bytes);
void *fl_adopt(FlContext *c, void *memory);
char *fl_string(FlContext *c, const char *text, size_t length);
char *fl_format(FlContext *c, const char *format, ...);
void fl_memory_free(FlContext *c);
_Noreturn void fl_fail(FlContext *c, const char *format, ...);
_Noreturn void fl_forced(FlContext *c, const char *message, size_t line);
void fl_vector_init(FlVector *v, size_t item_size);
void *fl_vector_push(FlContext *c, FlVector *v, const void *item);
size_t fl_index_find(const FlIndex *index, const char *key);
size_t fl_index_insert(FlContext *c, FlIndex *index, const char *key, size_t value);

FlText fl_text(const char *s);
bool fl_equal(FlText text, const char *s);
FlText fl_trim(FlText text);
FlText fl_slice(FlText text, size_t start, size_t length);
FlVector fl_tokens(FlContext *c, FlText text);
bool fl_name(FlText text);
bool fl_utf8_next(FlText text, size_t *offset, uint32_t *value);
void fl_utf8_validate(FlContext *c, FlText text);
FlVector fl_lines(FlContext *c, FlSource source);
const char *fl_name_string(FlContext *c, FlText text);

void fl_bit(FlContext *c, FlBits *bits, unsigned value);
void fl_byte(FlContext *c, FlBits *bits, uint8_t value);
void fl_append(FlContext *c, FlBits *bits, const FlBits *pattern);
void fl_ordered(FlContext *c, FlBits *bits, const FlBits *pattern, int order);
bool fl_literal_valid(FlText token);
FlBits fl_literal(FlContext *c, FlText token);
void fl_replace(FlContext *c, FlBits *out, size_t start, const FlReplace *spec, const FlBits *value);
FlNumber fl_number(FlContext *c, FlText token, unsigned base);
FlBits fl_number_bits(FlContext *c, FlNumber value, size_t width);
size_t fl_width(FlContext *c, FlText token, bool immediate);
FlBits fl_operand(FlContext *c, FlText token);
FlBits fl_initial_value(FlContext *c, FlText token, size_t width, size_t *natural);
const char *fl_message(FlContext *c, FlText token);
const char *fl_string_literal(FlContext *c, FlText token, const char *label);

void fl_parse_core(FlContext *c, FlSource source);
void fl_parse_data(FlContext *c, FlSource source);
void fl_parse_orchestrator(FlContext *c, FlSource source);
bool fl_directive(FlContext *c, FlText line);
void fl_import_directive(FlContext *c, const char *header, const char *prefix);
void fl_project_directive(FlContext *c, FlText line, const char *base);
const char *fl_quoted_path(FlContext *c, FlText token, const char *label);
size_t fl_column(FlContext *c, const FlTable *table, const char *name);
size_t fl_table_match(FlContext *c, FlTable *table, size_t column, const char *value);
const char *fl_cell(const FlTable *table, size_t row, size_t column);
const char *fl_column_name(const FlTable *table, size_t column);
FlBits fl_table_pattern(FlContext *c, const FlTable *table, size_t row, size_t column, const char *operation);
void fl_table_row(FlContext *c, FlTable *table, FlText line);
void fl_table_set(FlContext *c, FlTable *table, size_t row, size_t column, FlBits value);
void fl_program_init(FlContext *c, FlProgram *p);
void fl_compile_block(FlContext *c, FlBlock *block);
void fl_emit_line(FlContext *c, FlText line, FlBits *out);
void fl_execute(FlContext *c, FlProgram *program, FlVector tokens);
void fl_compile(FlContext *c, const FlSource sources[4]);

const char *fl_path_absolute(FlContext *c, const char *path);
const char *fl_path_parent(FlContext *c, const char *path);
const char *fl_path_join(FlContext *c, const char *parent, const char *path);
bool fl_path_equal(const char *left, const char *right);
FlSource fl_file_read(FlContext *c, const char *path);
FlSource fl_file_read_exact(FlContext *c, const char *path);
bool fl_file_write(const char *path, const uint8_t *data, size_t length);
bool fl_file_touch(FlContext *c, const char *path);
char **fl_arguments(int *argc, char **argv);
void fl_arguments_free(int argc, char **argv);
void fl_load_project(FlContext *c, const char *linker, FlSource sources[4]);
void fl_dependency(FlContext *c, const char *path);
void fl_load_memory(FlContext *c, FlText argument);
void fl_build_package(FlContext *c, const char *const *paths, size_t count);
void fl_write_package(FlContext *c);

#endif
