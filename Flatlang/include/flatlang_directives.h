#ifndef FLATLANG_DIRECTIVES_H
#define FLATLANG_DIRECTIVES_H

#include <stddef.h>
typedef struct FlContext FlContext;

/* Storage belongs to this compilation. Use a stable, unique key per state type. */
void *fl_directive_state(FlContext *context, const void *key, size_t size);
void *fl_directive_array(FlContext *context, size_t count, size_t element_size);
_Noreturn void fl_directive_error(FlContext *context, const char *message);

#endif
