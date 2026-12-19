#ifndef RIF_PATHS_H
#define RIF_PATHS_H

/* Returns an allocated UTF-8 path; the caller releases it with free(). */
char *rif_directives_header(const char *executable);

#endif
