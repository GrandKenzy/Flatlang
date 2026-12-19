#include "main.h"
#include "internal.h"

void TEST2(FlContext *context) {
    const char *path = fl_path_absolute(context, "test2.bin");
    if (!fl_file_touch(context, path))
        fl_fail(context, "#TEST2: no se pudo crear test2.bin");
}
