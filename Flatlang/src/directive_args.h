#ifndef FL_DIRECTIVE_ARGS_H
#define FL_DIRECTIVE_ARGS_H

#include "internal.h"

typedef union { size_t number; const char *text; } FlArg;
const FlArg *fl_directive_args(FlContext *c, FlText rest, const char *name, const char *signature);

#endif
