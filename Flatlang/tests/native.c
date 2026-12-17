#include "internal.h"
#include "fmem_format.h"

#define CHECK(expression) do { \
    if (!(expression)) { fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #expression); return false; } \
} while (0)

static bool index_tests(FlContext *c) {
    FlIndex index = {0};
    for (size_t i = 0; i < 5000; ++i) {
        const char *name = fl_format(c, "name_%zu", i);
        CHECK(fl_index_insert(c, &index, name, i) == i);
    }
    for (size_t i = 0; i < 5000; ++i)
        CHECK(fl_index_find(&index, fl_format(c, "name_%zu", i)) == i);
    CHECK(fl_index_insert(c, &index, "name_0", 1234) == 0);
    CHECK(fl_index_find(&index, "absent") == FL_NONE);
    CHECK(index.count == 5000);
    return true;
}

static bool bits_tests(FlContext *c) {
    FlBits bits = fl_literal(c, fl_text("111"));
    fl_byte(c, &bits, 0xA5);
    CHECK(bits.bits == 11 && bits.data[0] == 0xF4 && bits.data[1] == 0xA0);
    fl_append(c, &bits, &bits);
    CHECK(bits.bits == 22);
    FlBits destination = fl_literal(c, fl_text("0xABCD"));
    FlBits aliased = destination;
    aliased.bits = 8;
    FlReplace patch = {8, 4, SOURCE_PATTERN, 0, ""};
    fl_replace(c, &destination, 0, &patch, &aliased);
    CHECK(destination.bits == 16 && destination.data[0] == 0xAA && destination.data[1] == 0xBD);
    FlBits le = {0};
    fl_ordered(c, &le, &destination, ORDER_LE);
    CHECK(le.bits == 16 && le.data[0] == 0xBD && le.data[1] == 0xAA);
    return true;
}

static bool number_tests(FlContext *c) {
    const char *tokens[] = {"4660", "0x1234", "0b1001000110100"};
    for (size_t i = 0; i < 3; ++i) {
        FlNumber number = fl_number(c, fl_text(tokens[i]), 0);
        CHECK(number.natural_bits == 16 && number.length == 2);
        CHECK(number.data[0] == 0x34 && number.data[1] == 0x12);
        FlBits bits = fl_number_bits(c, number, 32);
        CHECK(bits.bits == 32 && bits.data[0] == 0 && bits.data[1] == 0 &&
              bits.data[2] == 0x12 && bits.data[3] == 0x34);
    }
    FlNumber big = fl_number(c, fl_text("18446744073709551616"), 0);
    CHECK(big.natural_bits == 128 && big.length == 9 && big.data[8] == 1);
    CHECK(!fl_number(c, fl_text("0x"), 0).natural_bits);
    CHECK(!fl_number(c, fl_text("-1"), 0).natural_bits);
    CHECK(fl_number(c, fl_text("0"), 0).natural_bits == 8);
    return true;
}

static bool utf8_tests(FlContext *c) {
    FlText unicode = fl_text("\xF0\x9F\x98\x80");
    size_t offset = 0;
    uint32_t code = 0;
    CHECK(fl_utf8_next(unicode, &offset, &code) && code == 0x1F600 && offset == 4);
    offset = 0;
    CHECK(!fl_utf8_next(fl_text("\xC0\xAF"), &offset, &code));
    offset = 0;
    CHECK(!fl_utf8_next(fl_text("\xED\xA0\x80"), &offset, &code));
    FlText text = fl_text("\xC2\xA0" "abc" "\xE3\x80\x80");
    fl_utf8_validate(c, text);
    CHECK(fl_equal(fl_trim(text), "abc"));
    return true;
}

static bool fmem_tests(FlContext *c) {
    uint8_t unaligned[17] = {0};
    fl_mem_put(unaligned + 1, UINT64_C(0xFEDCBA9876543210));
    CHECK(fl_mem_u64(unaligned + 1) == UINT64_C(0xFEDCBA9876543210));
    uint8_t empty[FM_HEADER] = {0};
    memcpy(empty, "FLMEM\0\r\n", 8);
    fl_mem_put(empty + 8, 1);
    fl_mem_put(empty + 16, FM_HEADER);
    fl_mem_put(empty + 40, FM_HEADER);
    fl_mem_put(empty + 48, FM_HEADER);
    fl_vector_init(&c->tables, sizeof(FlTable));
    fl_read_package(c, (FlSource){(const char *)empty, sizeof(empty)});
    CHECK(c->tables.length == 0);
    fl_write_package(c);
    CHECK(c->binary.bits == FM_HEADER * 8 && !memcmp(c->binary.data, empty, sizeof(empty)));
    return true;
}

static bool api_tests(void) {
    FlSource sources[] = {
        {"", 0}, {"EMISOR BYTE 0x00", 16},
        {"RULE Emit:\nBYTE 0xA5", 20}, {"Emit", 4}
    };
    /* Lengths are computed rather than depending on string terminators in the API. */
    for (size_t i = 0; i < 4; ++i) sources[i].length = strlen(sources[i].text);
    FlResult first = {0}, second = {0};
    CHECK(fl_compile_sources(sources, &first) == 0);
    CHECK(fl_compile_sources(sources, &second) == 0);
    CHECK(first.bit_count == 8 && first.byte_count == 1 && first.bytes[0] == 0xA5);
    fl_result_free(&first);
    CHECK(second.bytes[0] == 0xA5);
    fl_result_free(&first);
    fl_result_free(&second);
    const char *fatal = "RULE Emit:\nFERROR \"100% literal\"";
    sources[2] = (FlSource){fatal, strlen(fatal)};
    CHECK(fl_compile_sources(sources, &first) == 2);
    CHECK(first.orch_line == 2 && first.code_line == 1);
    CHECK(strstr(first.error, "100% literal") != NULL);
    fl_result_free(&first);
    sources[2] = (FlSource){"RULE Emit:\nBYTE 1", strlen("RULE Emit:\nBYTE 1")};
    CHECK(fl_compile_sources(sources, &first) == 1);
    fl_result_free(&first);
    return true;
}

int main(void) {
    FlContext *c = calloc(1, sizeof(*c));
    if (!c) return 1;
    volatile bool ok = false;
    if (!setjmp(c->abort))
        ok = index_tests(c) && bits_tests(c) && number_tests(c) && utf8_tests(c) &&
             fmem_tests(c) && api_tests();
    else fprintf(stderr, "unexpected error: %s\n", c->error);
    fl_memory_free(c);
    free(c);
    if (ok) printf("Native C tests OK\n");
    return ok ? 0 : 1;
}
