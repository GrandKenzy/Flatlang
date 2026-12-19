#include "buffer.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

int rif_buffer_append(RifBuffer *buffer, const char *data, size_t length) {
    if (buffer->length == SIZE_MAX || length > SIZE_MAX - buffer->length - 1) return 1;
    size_t needed = buffer->length + length + 1;
    if (needed > buffer->capacity) {
        size_t capacity = buffer->capacity ? buffer->capacity : 4096;
        while (capacity < needed) {
            if (capacity > SIZE_MAX / 2) { capacity = needed; break; }
            capacity *= 2;
        }
        char *grown = realloc(buffer->data, capacity);
        if (!grown) return 1;
        buffer->data = grown;
        buffer->capacity = capacity;
    }
    if (length) memcpy(buffer->data + buffer->length, data, length);
    buffer->length += length;
    buffer->data[buffer->length] = '\0';
    return 0;
}

void rif_buffer_free(RifBuffer *buffer) {
    free(buffer->data);
    *buffer = (RifBuffer){0};
}
