#ifndef RIF_STACK_H
#define RIF_STACK_H

#include "flatlang_directives.h"

typedef struct {
    size_t *fields;
    size_t capacity;
} RifStack;

RifStack *rif_stack(FlContext *context);

#endif
