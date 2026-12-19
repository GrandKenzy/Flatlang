#ifndef FL_TABLE_WRITE_H
#define FL_TABLE_WRITE_H

#include "internal.h"

typedef struct {
    FlBits bits;
    char *text;
} FlChangedCell;

struct FlChangedColumn {
    FlChangedCell **rows;
    FlIndex index;
    bool dirty;
};

static inline const FlChangedCell *fl_changed_cell(const FlTable *t, size_t row, size_t col) {
    return t->changes && t->changes[col].rows ? t->changes[col].rows[row] : NULL;
}

#endif
