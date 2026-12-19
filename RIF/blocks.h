#ifndef RIF_BLOCKS_H
#define RIF_BLOCKS_H

#include "buffer.h"

/* Translates RIF blocks to ordinary FlatLang tables; does not serialize FMEM. */
int rif_parse_blocks(const RifBuffer *source, const char *path, RifBuffer *tables);

#endif
