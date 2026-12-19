#include "main.h"
#include "internal.h"

void TEST(FlContext *context) {
    const char *path = fl_path_absolute(context, "test.bin");
    if (!fl_file_touch(context, path))
        fl_fail(context, "#TEST: no se pudo crear test.bin");
}
