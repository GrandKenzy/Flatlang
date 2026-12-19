#include "internal.h"

void fl_parse_orchestrator(FlContext *c, FlSource source) {
    c->phase = "ORCH"; c->line = 0;
    FlVector lines = fl_lines(c, source);
    size_t table_id = FL_NONE, block_id = FL_NONE, table_line = 0;
    bool point = false;
    for (size_t i = 0; i < lines.length; ++i) {
        FlLine line = FL_AT(FlLine, lines, i);
        c->line = line.number;
        if (fl_directive(c, line.text)) continue;
        if (table_id != FL_NONE) {
            FlTable *table = &FL_AT(FlTable, c->tables, table_id);
            if (fl_equal(line.text, "@END")) {
                if (!table->columns.length) fl_fail(c, "falta la fila semántica de %s", table->name);
                table_id = FL_NONE;
            } else fl_table_row(c, table, line.text);
            continue;
        }
        FlVector tokens = fl_tokens(c, line.text);
        FlText *t = tokens.items;
        bool writable = fl_equal(t[0], "@DTABLE");
        if (c->tables_only && !writable && !fl_equal(t[0], "@TABLE"))
            fl_fail(c, "el generador FMEM solo admite tablas");
        if (fl_equal(t[0], "LMEM")) {
            block_id = FL_NONE;
            fl_load_memory(c, fl_slice(line.text, 4, line.text.length - 4));
        } else if (writable || fl_equal(t[0], "@TABLE")) {
            block_id = FL_NONE;
            if (tokens.length != 2 || !fl_name(t[1]))
                fl_fail(c, "se esperaba %s nombre", writable ? "@DTABLE" : "@TABLE");
            const char *name = fl_name_string(c, t[1]);
            if (fl_index_find(&c->table_names, name) != FL_NONE) fl_fail(c, "tabla repetida: %s", name);
            FlTable table = {0};
            table.writable = writable;
            table.name = name;
            fl_vector_init(&table.columns, sizeof(const char *));
            fl_vector_init(&table.cells, sizeof(const char *));
            table_id = c->tables.length;
            table_line = line.number;
            fl_index_insert(c, &c->table_names, name, table_id);
            fl_vector_push(c, &c->tables, &table);
        } else if (fl_equal(t[0], "RULE") || fl_equal(t[0], "POINT")) {
            if (tokens.length != 2 || t[1].length < 2 || t[1].data[t[1].length - 1] != ':')
                fl_fail(c, "se esperaba RULE nombre: o POINT nombre:");
            FlText name_text = fl_slice(t[1], 0, t[1].length - 1);
            if (!fl_name(name_text)) fl_fail(c, "nombre de bloque inválido");
            const char *name = fl_name_string(c, name_text);
            point = fl_equal(t[0], "POINT");
            FlVector *blocks = point ? &c->points : &c->rules;
            FlIndex *names = point ? &c->point_names : &c->rule_names;
            if (fl_index_find(names, name) != FL_NONE) fl_fail(c, "%s repetido: %s", point ? "punto" : "regla", name);
            FlBlock block = {0};
            block.name = name; block.line = line.number;
            fl_vector_init(&block.source, sizeof(FlLine));
            fl_program_init(c, &block.program);
            block_id = blocks->length;
            fl_index_insert(c, names, name, block_id);
            fl_vector_push(c, blocks, &block);
        } else if (block_id != FL_NONE) {
            FlVector *blocks = point ? &c->points : &c->rules;
            fl_vector_push(c, &FL_AT(FlBlock, *blocks, block_id).source, &line);
        } else fl_fail(c, "se esperaba @TABLE, @DTABLE, RULE o POINT");
    }
    if (table_id != FL_NONE) {
        c->line = table_line;
        fl_fail(c, "falta @END para %s", FL_AT(FlTable, c->tables, table_id).name);
    }
    for (size_t i = 0; i < c->points.length; ++i) fl_compile_block(c, &FL_AT(FlBlock, c->points, i));
    for (size_t i = 0; i < c->rules.length; ++i) fl_compile_block(c, &FL_AT(FlBlock, c->rules, i));
}
