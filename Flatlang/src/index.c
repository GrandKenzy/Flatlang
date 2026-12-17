#include "internal.h"

static uint32_t hash_string(const char *key) {
    uint32_t hash = UINT32_C(2166136261);
    while (*key) hash = (hash ^ (unsigned char)*key++) * UINT32_C(16777619);
    return hash;
}

size_t fl_index_find(const FlIndex *index, const char *key) {
    if (!index->capacity) return FL_NONE;
    size_t mask = index->capacity - 1;
    size_t slot = hash_string(key) & mask;
    while (index->values[slot] != FL_NONE) {
        if (!strcmp(index->keys[slot], key)) return index->values[slot];
        slot = (slot + 1) & mask;
    }
    return FL_NONE;
}

static void place(FlIndex *index, const char *key, size_t value) {
    size_t mask = index->capacity - 1;
    size_t slot = hash_string(key) & mask;
    while (index->values[slot] != FL_NONE) slot = (slot + 1) & mask;
    index->keys[slot] = key;
    index->values[slot] = value;
    index->count++;
}

size_t fl_index_insert(FlContext *c, FlIndex *index, const char *key, size_t value) {
    size_t found = fl_index_find(index, key);
    if (found != FL_NONE) return found;
    if (!index->capacity || index->count + 1 >= index->capacity - index->capacity / 3) {
        FlIndex old = *index;
        if (old.capacity > SIZE_MAX / 2 / sizeof(size_t)) fl_fail(c, "índice demasiado grande");
        index->capacity = old.capacity ? old.capacity * 2 : 8;
        index->count = 0;
        index->keys = fl_alloc(c, index->capacity * sizeof(*index->keys));
        index->values = fl_alloc(c, index->capacity * sizeof(*index->values));
        for (size_t i = 0; i < index->capacity; ++i) index->values[i] = FL_NONE;
        for (size_t i = 0; i < old.capacity; ++i)
            if (old.values[i] != FL_NONE) place(index, old.keys[i], old.values[i]);
    }
    place(index, key, value);
    return value;
}
