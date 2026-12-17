"""Comportamiento de inmediatos y conversiones desde los archivos fuente."""

import unittest

from core import FlatLangError, compile_sources


CORE = "\n".join(
    [f"DEFINE W{width} 0x" + "00" * (width // 8)
     for width in (8, 16, 32, 64, 128, 256)]
    + ["DEFINE EMPTY NLL", "EMISOR BYTE W8", "EMISOR BIT 0"]
)


def compile_code(orch: str, code: str):
    return compile_sources([], CORE.splitlines(), orch.splitlines(), code.splitlines())


class ImmediateTests(unittest.TestCase):
    def test_decimal_hex_binary_and_leading_zeroes_represent_the_same_value(self):
        source = "RULE Emit:\nIFSLOT IMM W16\nPUT ?value\nENDIFSLOT"
        for token in ("123", "0x7B", "0b1111011", "000123", "0x00007b", "0b0001111011"):
            with self.subTest(token=token):
                result = compile_code(source, f"Emit {token}")
                self.assertEqual(result.code.bit_length, 16)
                self.assertEqual(bytes(result.code.data), b"\x00\x7B")
        result = compile_code(source, "Emit 10")
        self.assertEqual(bytes(result.code.data), b"\x00\x0A")

    def test_zero_and_values_with_wide_literal_padding_fit_a_byte(self):
        source = "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT"
        for token, expected in (("0", 0), ("0x0000000001", 1), ("0b0000000001", 1)):
            with self.subTest(token=token):
                result = compile_code(source, f"Emit {token}")
                self.assertEqual(result.code.bit_length, 8)
                self.assertEqual(bytes(result.code.data), bytes([expected]))

    def test_elif_uses_natural_widths_8_16_32_64_128_and_consumes_once(self):
        source = "RULE Emit:\n"
        widths = (8, 16, 32, 64, 128)
        for index, width in enumerate(widths):
            keyword = "IFSLOT" if index == 0 else "ELIFSLOT"
            source += f"{keyword} IMM W{width}\nBYTE 0x{index:02X}\nPUT ?value BE\n"
        source += "ENDIFSLOT"
        for value in (0, 255, 256, 65535, 65536, (1 << 32) - 1, 1 << 32,
                      (1 << 64) - 1, 1 << 64, (1 << 128) - 1):
            with self.subTest(value=value):
                index = next(i for i, width in enumerate(widths) if value < (1 << width))
                result = compile_code(source, f"Emit {value}")
                expected = bytes([index]) + value.to_bytes(widths[index] // 8, "big")
                self.assertEqual(bytes(result.code.data), expected)
                self.assertEqual(result.code.bit_length, len(expected) * 8)

    def test_large_values_do_not_depend_on_python_integer_parsing(self):
        value = (1 << 200) + 0x1234
        source = "RULE Emit:\nIFSLOT IMM W256\nPUT ?value LE\nENDIFSLOT"
        for token in (str(value), hex(value), bin(value)):
            with self.subTest(token=token):
                result = compile_code(source, f"Emit {token}")
                self.assertEqual(bytes(result.code.data), value.to_bytes(32, "little"))

    def test_width_can_be_an_exact_bit_pattern(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM 00000000\nPUT ?value\nENDIFSLOT", "Emit 255"
        )
        self.assertEqual(bytes(result.code.data), b"\xFF")

    def test_invalid_widths_are_rejected_while_reading_orch(self):
        for width in ("0", "000000", "0x000000", "EMPTY", "NLL"):
            with self.subTest(width=width):
                with self.assertRaisesRegex(FlatLangError, "ORCH.flang"):
                    compile_code(f"RULE Emit:\nIFSLOT IMM {width}\nPUT ?value\nENDIFSLOT", "")

    def test_invalid_and_overflowing_operands_are_rejected_without_truncation(self):
        source = "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT"
        for token in ("-1", "+1", "256", "0x100", "0b100000000", "0x", "0xGG",
                      "0b", "0b102", "1.5", "1e3", "１２３", "RAX"):
            with self.subTest(token=token):
                with self.assertRaisesRegex(FlatLangError, "CODE.flang"):
                    compile_code(source, f"Emit {token}")

    def test_missing_or_extra_operands_are_rejected(self):
        source = "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT"
        for code, error in (("Emit", "falta el slot 1"), ("Emit 1 2", "slot 2 inesperado")):
            with self.subTest(code=code):
                with self.assertRaisesRegex(FlatLangError, error):
                    compile_code(source, code)

    def test_table_immediate_and_else_share_the_pending_operand(self):
        source = (
            "@TABLE T\n| name | value |\n| RAX | 0xBEEF |\n@END\n"
            "RULE Emit:\nIFSLOT $T.name\nPUT ?value LE\n"
            "ELIFSLOT IMM W16\nPUT ?value LE\n"
            "ELSESLOT\nBYTE 0xFF\nENDIFSLOT"
        )
        result = compile_code(source, "Emit RAX\nEmit 4660\nEmit Other")
        self.assertEqual(bytes(result.code.data), bytes.fromhex("EF BE 34 12 FF"))
        source = (
            "@TABLE T\n| name | value |\n| RAX | 0xBEEF |\n@END\n"
            "RULE Emit:\nIFSLOT IMM W16\nPUT ?value LE\n"
            "ELIFSLOT $T.name\nPUT ?value BE\nENDIFSLOT"
        )
        result = compile_code(source, "Emit 4660\nEmit RAX")
        self.assertEqual(bytes(result.code.data), bytes.fromhex("34 12 BE EF"))

    def test_else_consumes_an_overflowing_immediate(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nELSESLOT\nBYTE 0xFF\nENDIFSLOT",
            "Emit 256",
        )
        self.assertEqual(bytes(result.code.data), b"\xFF")

    def test_no_match_keeps_the_operand_for_a_later_slot(self):
        result = compile_code(
            "POINT Tail:\nBYTE 0xFF\nRULE Emit:\n"
            "IFSLOT IMM W8\nPUT ?value\nENDIFSLOT\nSLOT Tail",
            "Emit Tail",
        )
        self.assertEqual(bytes(result.code.data), b"\xFF")

    def test_following_slots_remain_required_and_numbers_are_parsed_per_position(self):
        source = (
            "POINT Tail:\nBYTE 0xFF\nRULE Emit:\n"
            "IFSLOT IMM W16\nPUT ?value LE\nENDIFSLOT\n"
            "IFSLOT IMM W8\nPUT ?value\nENDIFSLOT\nSLOT Tail"
        )
        result = compile_code(source, "Emit 0x1234 0xAB Tail")
        self.assertEqual(bytes(result.code.data), bytes.fromhex("34 12 AB FF"))
        with self.assertRaisesRegex(FlatLangError, "falta el slot 3"):
            compile_code(source, "Emit 0x1234 0xAB")

    def test_nested_table_and_immediate_contexts_restore_value_correctly(self):
        result = compile_code(
            "@TABLE T\n| name | value |\n| RAX | 0xBEEF |\n@END\n"
            "RULE Emit:\nIFSLOT IMM W16\nPUT ?value BE\n"
            "IFSLOT $T.name\nPUT ?value BE\n"
            "IFSLOT IMM W8\nPUT ?value\nENDIFSLOT\n"
            "PUT ?value LE\nENDIFSLOT\nPUT ?value LE\nENDIFSLOT",
            "Emit 0x1234 RAX 85",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("12 34 BE EF 55 EF BE 34 12"))

    def test_nested_else_restores_the_outer_immediate(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W16\n"
            "IFSLOT IMM W8\nPUT ?value\nELSESLOT\nBYTE 0xFF\nENDIFSLOT\n"
            "PUT ?value LE\nENDIFSLOT",
            "Emit 0x1234 256",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("FF 34 12"))

    def test_rejects_wrong_field_context_and_malformed_syntax(self):
        cases = (
            "IFSLOT IMM",
            "IFSLOT IMM W8 W16",
            "IFSLOT IMM W8\nPUT ?opcode\nENDIFSLOT",
            "IFSLOT IMM W8\nENDIFSLOT\nPUT ?value",
            "IFSLOT IMM W8\nELSESLOT\nPUT ?value\nENDIFSLOT",
            "IFSLOT IMM W8\nPUT ?value XX\nENDIFSLOT",
            "IFSLOT IMM W8\nPUT ?value LE BE\nENDIFSLOT",
            "IFSLOT IMM W8\nPUT value\nENDIFSLOT",
        )
        for body in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FlatLangError, "ORCH.flang"):
                    compile_code("RULE Emit:\n" + body, "")


class ByteOrderTests(unittest.TestCase):
    def test_default_be_le_and_be_preserve_the_captured_value(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W16\n"
            "PUT ?value\nPUT ?value LE\nPUT ?value BE\nPUT ?value LE\nENDIFSLOT",
            "Emit 0x1234",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("12 34 34 12 12 34 34 12"))

    def test_zero_extension_happens_before_endian_conversion(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W32\nPUT ?value LE\nPUT ?value BE\nENDIFSLOT",
            "Emit 0x1234",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("34 12 00 00 00 00 12 34"))

    def test_conversion_is_allowed_after_a_partial_output_byte(self):
        result = compile_code(
            "RULE Emit:\nBIT 1\nIFSLOT IMM W16\nPUT ?value LE\nENDIFSLOT",
            "Emit 0x1234",
        )
        self.assertEqual(result.code.bit_length, 17)
        self.assertEqual(bytes(result.code.data), bytes.fromhex("9A 09 00"))

    def test_table_bytes_can_use_either_order(self):
        result = compile_code(
            "@TABLE T\n| name | bits |\n| RAX | 0x00123456 |\n@END\n"
            "RULE Emit:\nIFSLOT $T.name\nPUT ?bits LE\nPUT ?bits BE\nENDIFSLOT",
            "Emit RAX",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("56 34 12 00 00 12 34 56"))

    def test_explicit_byte_order_requires_complete_source_bytes(self):
        for bits in ("000", "0xF"):
            for order in ("LE", "BE"):
                with self.subTest(bits=bits, order=order):
                    with self.assertRaisesRegex(FlatLangError, "bytes completos"):
                        compile_code(
                            f"@TABLE T\n| name | bits |\n| RAX | {bits} |\n@END\n"
                            f"RULE Emit:\nIFSLOT $T.name\nPUT ?bits {order}\nENDIFSLOT",
                            "Emit RAX",
                        )


if __name__ == "__main__":
    unittest.main()
