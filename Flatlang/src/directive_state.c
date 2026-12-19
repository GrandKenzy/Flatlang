#include "internal.h"
#include "flatlang_directives.h"

typedef struct {
    const void *key;
    size_t size;
    void *data;
} DirectiveState;

void *fl_directive_state(FlContext *c, const void *key, size_t size) {
    if (!key || !size) fl_fail(c, "estado de directiva inválido");
    FlVector *states = &c->directive_states;
    if (!states->item_size) fl_vector_init(states, sizeof(DirectiveState));
    for (size_t i = 0; i < states->length; ++i) {
        DirectiveState state = FL_AT(DirectiveState, *states, i);
        if (state.key != key) continue;
        if (size != state.size) fl_fail(c, "tamaño de estado de directiva incompatible");
        return state.data;
    }
    DirectiveState state = {key, size, fl_alloc(c, size)};
    fl_vector_push(c, states, &state);
    return state.data;
}

void *fl_directive_array(FlContext *c, size_t count, size_t size) {
    if (!count || !size || count > PTRDIFF_MAX / size)
        fl_fail(c, "tamaño de reserva de directiva inválido");
    void *data = calloc(count, size);
    if (!data) fl_fail(c, "memoria insuficiente para la directiva");
    return fl_adopt(c, data);
}

_Noreturn void fl_directive_error(FlContext *c, const char *message) {
    fl_fail(c, "%s", message);
}
