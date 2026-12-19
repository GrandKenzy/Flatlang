#include "flatlang.h"
#include "../directives/stack.h"

int main(int argc, char **argv) {
    FlResult first = {0}, second = {0};
    int failed = 1;
    if (argc != 2 || fl_compile_project(argv[1], &first) ||
        fl_compile_project(argv[1], &second)) goto done;
    RifStack *a = rif_stack(first.owner);
    RifStack *b = rif_stack(second.owner);
    if (first.bit_count || second.bit_count || !a->fields || !b->fields ||
        a->fields == b->fields || a->capacity != 60 || b->capacity != 60) goto done;
    a->fields[59] = SIZE_MAX;
    failed = b->fields[59] != 0 || rif_stack(first.owner)->fields[59] != SIZE_MAX;
done:
    fl_result_free(&first);
    fl_result_free(&second);
    return failed;
}
