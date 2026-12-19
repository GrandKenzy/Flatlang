#ifndef RIF_BUILD_FILES_H
#define RIF_BUILD_FILES_H

#define RIF_BUILD_DIRECTORY "rif_flang_build_temp"
#define RIF_TABLES_PATH RIF_BUILD_DIRECTORY "/tablas.flang"
#define RIF_PACKAGE_PATH RIF_BUILD_DIRECTORY "/bloques.fmem"

int rif_prepare_build(const char *executable);
int rif_activate_memory(void);
int rif_check_input(const char *input);

#endif
