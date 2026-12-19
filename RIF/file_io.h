#ifndef RIF_FILE_IO_H
#define RIF_FILE_IO_H

#include "buffer.h"
#include <stdio.h>

FILE *rif_open_file(const char *path, const char *mode);
int rif_read_file(const char *path, RifBuffer *buffer);
int rif_write_file(const char *path, const char *data, size_t length);
char *rif_input_argument(const char *fallback);
int rif_same_file(const char *first, const char *second);

#endif
