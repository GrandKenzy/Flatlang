#ifndef RIF_BUFFER_H
#define RIF_BUFFER_H

#include <stddef.h>

typedef struct {
    char *data;
    size_t length, capacity;
} RifBuffer;

int rif_buffer_append(RifBuffer *buffer, const char *data, size_t length);
void rif_buffer_free(RifBuffer *buffer);

#endif
