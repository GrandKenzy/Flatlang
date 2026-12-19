#include "rifdir.h"
#include "stack.h"

RifStack *rif_stack(FlContext *context) {
    static const char key = 0;
    return fl_directive_state(context, &key, sizeof(RifStack));
}

void SETSTACK(FlContext *context, size_t capacity) {
    if (!capacity) fl_directive_error(context, "SETSTACK requiere una capacidad positiva");
    RifStack *stack = rif_stack(context);
    if (stack->fields) fl_directive_error(context, "SETSTACK ya se declaró en esta compilación");
    stack->fields = fl_directive_array(context, capacity, sizeof(*stack->fields));
    stack->capacity = capacity;
}
