#include "internal.h"
#include <stddef.h>

struct FlMemory {
    FlMemory *next;
    size_t used, capacity;
    void *external;
    max_align_t alignment;
    unsigned char data[];
};

static _Noreturn void out_of_memory(FlContext *c) {
    c->status = 1;
    c->error = "memoria insuficiente";
    longjmp(c->abort, 1);
}

void *fl_alloc(FlContext *c, size_t bytes) {
    const size_t align = _Alignof(max_align_t);
    if (!bytes) bytes = 1;
    if (bytes > SIZE_MAX - align - sizeof(FlMemory)) out_of_memory(c);
    FlMemory *block = c->memory;
    size_t offset = block ? (block->used + align - 1) / align * align : 0;
    if (!block || offset > block->capacity || bytes > block->capacity - offset) {
        size_t capacity = bytes > 65536 ? bytes : 65536;
        block = malloc(sizeof(*block) + capacity);
        if (!block) out_of_memory(c);
        block->next = c->memory;
        block->used = 0;
        block->capacity = capacity;
        block->external = NULL;
        c->memory = block;
        offset = 0;
    }
    void *result = block->data + offset;
    memset(result, 0, bytes);
    block->used = offset + bytes;
    return result;
}

void *fl_adopt(FlContext *c, void *memory) {
    FlMemory *block = malloc(sizeof(*block));
    if (!block) { free(memory); out_of_memory(c); }
    block->next = c->memory;
    block->used = block->capacity = 0;
    block->external = memory;
    c->memory = block;
    return memory;
}

char *fl_string(FlContext *c, const char *text, size_t length) {
    if (length == SIZE_MAX) out_of_memory(c);
    char *result = fl_alloc(c, length + 1);
    if (length) memcpy(result, text, length);
    return result;
}

static char *format_args(FlContext *c, const char *format, va_list args) {
    va_list copy;
    va_copy(copy, args);
    int count = vsnprintf(NULL, 0, format, copy);
    va_end(copy);
    if (count < 0) out_of_memory(c);
    char *result = fl_alloc(c, (size_t)count + 1);
    vsnprintf(result, (size_t)count + 1, format, args);
    return result;
}

char *fl_format(FlContext *c, const char *format, ...) {
    va_list args;
    va_start(args, format);
    char *result = format_args(c, format, args);
    va_end(args);
    return result;
}

_Noreturn void fl_fail(FlContext *c, const char *format, ...) {
    va_list args;
    va_start(args, format);
    const char *body = format_args(c, format, args);
    va_end(args);
    if (c->phase && c->line)
        c->error = fl_format(c, "%s.flang, línea %zu: %s", c->phase, c->line, body);
    else if (c->phase) c->error = fl_format(c, "%s: %s", c->phase, body);
    else c->error = body;
    c->status = 1;
    longjmp(c->abort, 1);
}

_Noreturn void fl_forced(FlContext *c, const char *message, size_t line) {
    c->orch_line = line;
    c->error = fl_format(c, "CODE.flang, línea %zu: ORCH, línea %zu: FERROR: %s",
                         c->code_line, line, message);
    c->status = 2;
    longjmp(c->abort, 1);
}

void fl_vector_init(FlVector *v, size_t item_size) { v->item_size = item_size; }

void *fl_vector_push(FlContext *c, FlVector *v, const void *item) {
    if (!v->item_size || v->length == SIZE_MAX) out_of_memory(c);
    if (v->length == v->capacity) {
        size_t capacity = v->capacity ? v->capacity : 8;
        if (v->capacity) {
            if (capacity > SIZE_MAX / 2) out_of_memory(c);
            capacity *= 2;
        }
        if (capacity > SIZE_MAX / v->item_size) out_of_memory(c);
        void *items = fl_alloc(c, capacity * v->item_size);
        if (v->length) memcpy(items, v->items, v->length * v->item_size);
        v->items = items;
        v->capacity = capacity;
    }
    void *result = (unsigned char *)v->items + v->length * v->item_size;
    if (item) memcpy(result, item, v->item_size);
    else memset(result, 0, v->item_size);
    v->length++;
    return result;
}

void fl_memory_free(FlContext *c) {
    if (c->pending_file) fclose(c->pending_file);
    FlMemory *block = c->memory;
    while (block) {
        FlMemory *next = block->next;
        free(block->external);
        free(block);
        block = next;
    }
    c->memory = NULL;
}
