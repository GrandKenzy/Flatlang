#include "directive_args.h"

static size_t decimal(FlContext *c, FlText token, const char *name, size_t position) {
    size_t value = 0;
    for (size_t i = 0; i < token.length; ++i) {
        unsigned digit = (unsigned char)token.data[i] - (unsigned)'0';
        if (digit > 9 || value > (SIZE_MAX - digit) / 10)
            fl_fail(c, "%s: argumento %zu requiere un entero decimal size_t", name, position);
        value = value * 10 + digit;
    }
    return value;
}

const FlArg *fl_directive_args(FlContext *c, FlText rest, const char *name, const char *signature) {
    size_t count = strlen(signature);
    if (!count && rest.length) fl_fail(c, "la directiva %s no recibe argumentos", name);
    FlArg *args = count ? fl_alloc(c, count * sizeof(*args)) : NULL;
    for (size_t i = 0; i < count; ++i) {
        if (!rest.length) fl_fail(c, "%s: se esperaban %zu argumentos", name, count);
        size_t end = 0;
        if (signature[i] == 's') {
            if (rest.data[0] != '"') fl_fail(c, "%s: argumento %zu requiere string", name, i + 1);
            end = 1;
            while (end < rest.length && rest.data[end] != '"') {
                if (rest.data[end] == '\\') end++;
                end++;
            }
            if (end >= rest.length) fl_fail(c, "%s: string sin cierre", name);
            args[i].text = fl_string_literal(c, fl_slice(rest, 0, ++end), name);
            if (end < rest.length && rest.data[end] != ' ' && rest.data[end] != '\t')
                fl_fail(c, "%s: falta separador tras string", name);
        } else {
            while (end < rest.length && rest.data[end] != ' ' && rest.data[end] != '\t') end++;
            args[i].number = decimal(c, fl_slice(rest, 0, end), name, i + 1);
        }
        rest = fl_trim(fl_slice(rest, end, rest.length - end));
    }
    if (rest.length) fl_fail(c, "%s: sobran argumentos", name);
    return args;
}
