"""Reemplazos de campos exactos y aislamiento entre instrucciones de CODE."""

import unittest

from core import FlatLangError, compile_sources
from core.bits import BitBuffer, append_literal
from core.replacement import replace_bits


CORE = (
    "DEFINE W8 0x00\nDEFINE W16 0x0000\nDEFINE DATO 0x35\n"
    "DEFINE EMPTY NLL\nEMISOR BIT 0\nEMISOR BYTE W8\nEMISOR WORD W16"
)


def compile_code(orch: str, code: str, data: str = ""):
    return compile_sources(data.splitlines(), CORE.splitlines(), orch.splitlines(), code.splitlines())


def pattern(token: str) -> BitBuffer:
    result = BitBuffer()
    append_literal(result, token, 1)
    return result


class ReplaceTests(unittest.TestCase):
    def test_one_bit_can_be_cleared_and_set(self):
        result = compile_code(
            "RULE Clear:\nBYTE 0xFF\nREPLACE 1 0 0\n"
            "RULE Set:\nBYTE 0x00\nREPLACE 0 0 1",
            "Clear\nSet",
        )
        self.assertEqual(result.code.bit_length, 16)
        self.assertEqual(bytes(result.code.data), bytes.fromhex("7F 80"))

    def test_width_is_the_pattern_length_including_leading_zeroes(self):
        result = compile_code(
            "RULE Emit:\nBYTE 0xFF\nREPLACE 0000 0 0000",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), b"\x0F")
        self.assertEqual(result.code.bit_length, 8)

    def test_definition_and_data_reservation_are_accepted(self):
        result = compile_code(
            "RULE Emit:\nWORD 0xFFFF\nREPLACE W8 0 DATO\nREPLACE W8 8 BUFFER",
            "Emit",
            data="BUFFER W8 = 170",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("35 AA"))

    def test_data_push_and_previous_code_are_preserved(self):
        result = compile_code(
            "RULE Before:\nBYTE 0xAA\n"
            "RULE Patch:\nBYTE 0xFF\nREPLACE W8 0 DATO",
            "Before\nPatch\nPatch",
            data="BUFFER W8 = 204\nPUSH BUFFER",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("AA 35 35"))
        self.assertEqual(bytes(result.binary().data), bytes.fromhex("CC AA 35 35"))

    def test_instruction_relative_offset_works_after_partial_byte(self):
        result = compile_code(
            "RULE Before:\nBIT 1\nRULE Patch:\nBYTE 0xFF\nREPLACE 1 0 0",
            "Before\nPatch",
        )
        self.assertEqual(result.code.bit_length, 9)
        self.assertEqual(bytes(result.code.data), bytes.fromhex("BF 80"))

    def test_replace_can_cross_byte_boundaries(self):
        result = compile_code(
            "RULE Emit:\nWORD 0xFFFF\nREPLACE W8 4 0x00",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("F0 0F"))
        self.assertEqual(result.code.bit_length, 16)

    def test_overlapping_replacements_run_in_source_order(self):
        result = compile_code(
            "RULE Emit:\nBYTE 0xFF\nREPLACE 1111 0 1010\n"
            "REPLACE 1111 2 0000\nBYTE 0xAA",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("83 AA"))
        self.assertEqual(result.code.bit_length, 16)

    def test_decimal_offsets_reach_last_bit_without_using_storage_padding(self):
        result = compile_code(
            "RULE Emit:\nWORD 0xFFFF\nREPLACE 1 15 0",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("FF FE"))
        with self.assertRaisesRegex(FlatLangError, "fuera de la instrucción"):
            compile_code("RULE Emit:\nBIT 1\nREPLACE 1 1 0", "Emit")

    def test_table_field_can_replace_an_existing_field(self):
        result = compile_code(
            "@TABLE T\n| name | opcode |\n| RAX | 000 |\n| RBX | 101 |\n@END\n"
            "RULE Emit:\nBYTE 0x50\nIFSLOT $T.name\n"
            "REPLACE 111 5 ?opcode\nENDIFSLOT",
            "Emit RAX\nEmit RBX",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("50 55"))

    def test_immediate_value_uses_the_captured_width_and_keeps_its_value(self):
        result = compile_code(
            "RULE Emit:\nWORD 0xFFFF\nIFSLOT IMM W16\n"
            "REPLACE W16 0 ?value\nPUT ?value LE\nENDIFSLOT",
            "Emit 0x1234",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("12 34 34 12"))

    def test_nested_contexts_restore_the_source_of_replacement(self):
        result = compile_code(
            "@TABLE T\n| name | value |\n| RAX | 0xAA |\n@END\n"
            "RULE Emit:\nWORD 0xFFFF\nIFSLOT $T.name\n"
            "IFSLOT IMM W8\nREPLACE W8 8 ?value\nENDIFSLOT\n"
            "REPLACE W8 0 ?value\nENDIFSLOT",
            "Emit RAX 85",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("AA 55"))

    def test_point_bits_already_emitted_by_slot_can_be_replaced(self):
        result = compile_code(
            "POINT Tail:\nBYTE 0xFF\n"
            "RULE Emit:\nBYTE 0xAA\nSLOT Tail\nREPLACE W8 8 0x00",
            "Emit Tail",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("AA 00"))
        self.assertEqual(result.points.entries[0].bits.data, bytearray([0xFF]))

    def test_unselected_branches_do_not_replace_bits(self):
        result = compile_code(
            "RULE Emit:\nBYTE 0xFF\nIFSLOT IMM W8\nREPLACE W8 100 0x00\n"
            "ELSESLOT\nREPLACE 1 0 0\nENDIFSLOT",
            "Emit Other",
        )
        self.assertEqual(bytes(result.code.data), b"\x7F")

    def test_future_emission_does_not_make_a_range_valid_early(self):
        with self.assertRaisesRegex(FlatLangError, "fuera de la instrucción"):
            compile_code(
                "RULE Emit:\nBYTE 0xFF\nREPLACE W8 8 0x00\nBYTE 0xAA",
                "Emit",
            )

    def test_empty_current_instruction_cannot_modify_previous_instruction(self):
        with self.assertRaisesRegex(FlatLangError, "emitidos 0 bits"):
            compile_code(
                "RULE Before:\nBYTE 0xAA\n"
                "RULE Patch:\nREPLACE W8 0 0x00\nBYTE 0xFF",
                "Before\nPatch",
            )

    def test_static_width_mismatch_is_rejected_before_executing_code(self):
        for operand in ("0", "0x0000", "EMPTY"):
            with self.subTest(operand=operand):
                with self.assertRaisesRegex(FlatLangError, "REPLACE espera 8 bits"):
                    compile_code(f"RULE Emit:\nBYTE 0xFF\nREPLACE W8 0 {operand}", "")

    def test_dynamic_width_mismatch_is_rejected(self):
        cases = (
            ("IFSLOT IMM W16\nREPLACE W8 0 ?value\nENDIFSLOT", "Emit 1"),
            (
                "IFSLOT $T.name\nREPLACE W8 0 ?bits\nENDIFSLOT",
                "Emit RAX",
            ),
        )
        table = "@TABLE T\n| name | bits |\n| RAX | 111 |\n@END\n"
        for body, code in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FlatLangError, "REPLACE espera 8 bits"):
                    compile_code(table + "RULE Emit:\nBYTE 0xFF\n" + body, code)

    def test_offsets_are_decimal_nonnegative_and_bounded(self):
        for offset in ("-1", "+1", "1.5", "0x01", "0b1", "１２", "18446744073709551616"):
            with self.subTest(offset=offset):
                with self.assertRaisesRegex(FlatLangError, "ORCH.flang"):
                    compile_code(f"RULE Emit:\nBYTE 0xFF\nREPLACE 1 {offset} 0", "")
        with self.assertRaisesRegex(FlatLangError, "fuera de la instrucción"):
            compile_code(
                "RULE Emit:\nBYTE 0xFF\nREPLACE 1 18446744073709551615 0", "Emit"
            )

    def test_invalid_syntax_references_and_contexts_are_rejected(self):
        bodies = (
            "REPLACE",
            "REPLACE W8 0",
            "REPLACE W8 0 0x00 LE",
            "REPLACE NLL 0 0",
            "REPLACE W8 0 Missing",
            "REPLACE W8 0 0xGG",
            "REPLACE W8 0 ?value",
            "IFSLOT IMM W8\nREPLACE W8 0 ?missing\nENDIFSLOT",
            "IFSLOT IMM W8\nELSESLOT\nREPLACE W8 0 ?value\nENDIFSLOT",
        )
        for body in bodies:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FlatLangError, "ORCH.flang"):
                    compile_code("RULE Emit:\nBYTE 0xFF\n" + body, "")

    def test_replace_requires_a_rule_or_point_body(self):
        with self.assertRaisesRegex(FlatLangError, "solo se permite dentro de RULE o POINT"):
            compile_code("REPLACE 1 0 0", "")
        result = compile_code(
            "POINT P:\nBIT 1\nREPLACE 1 0 0\nRULE Emit:\nSLOT P",
            "Emit P",
        )
        self.assertEqual(result.code.bit_length, 1)
        self.assertEqual(bytes(result.code.data), b"\x00")

    def test_table_words_are_not_silently_interpreted_as_patterns(self):
        with self.assertRaisesRegex(FlatLangError, "REPLACE .*requiere bits o hexadecimal"):
            compile_code(
                "@TABLE T\n| name | bits |\n| RAX | DATO |\n@END\n"
                "RULE Emit:\nBYTE 0xFF\nIFSLOT $T.name\nREPLACE W8 0 ?bits\nENDIFSLOT",
                "Emit RAX",
            )


class ReplaceBufferTests(unittest.TestCase):
    def test_invalid_width_and_range_leave_destination_unchanged(self):
        output = pattern("0xABCD")
        original = bytes(output.data)
        for width, offset, bits in ((8, 0, "1"), (8, 9, "0x00"), (8, -1, "0x00")):
            with self.subTest(width=width, offset=offset):
                with self.assertRaises(FlatLangError):
                    replace_bits(output, 0, width, offset, pattern(bits), 1)
                self.assertEqual(bytes(output.data), original)
                self.assertEqual(output.bit_length, 16)

    def test_overlapping_source_bytes_are_snapshotted(self):
        output = pattern("0xABCD")
        aliased = BitBuffer(output.data, 8)
        output.replace_pattern(4, aliased, 1)
        self.assertEqual(bytes(output.data), bytes.fromhex("AA BD"))
        self.assertEqual(output.bit_length, 16)
