"""Transferencia de lógica a POINT y condiciones que inspeccionan operandos."""

import unittest

from core import FlatLangError, compile_sources


CORE = (
    "DEFINE W8 0x00\nDEFINE W16 0x0000\n"
    "EMISOR BYTE W8\nEMISOR WORD W16\nEMISOR BIT 0"
)
TABLE = "@TABLE T\n| name | value |\n| RAX | 0xA1 |\n@END\n"


def compile_code(orch: str, code: str):
    return compile_sources([], CORE.splitlines(), orch.splitlines(), code.splitlines())


class JumpTests(unittest.TestCase):
    def test_forward_point_jump_does_not_return_or_require_an_operand(self):
        result = compile_code(
            "RULE Emit:\nBYTE 0xAA\nJUMP Next\nBYTE 0xFF\n"
            "POINT Next:\nBYTE 0xBB",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("AA BB"))

    def test_backward_point_jump_finishes_before_the_next_point(self):
        result = compile_code(
            "POINT Before:\nBYTE 0xA1\nPOINT After:\nBYTE 0xA2\n"
            "RULE Emit:\nJUMP Before",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), b"\xA1")

    def test_jump_from_point_to_point_abandons_both_origins(self):
        result = compile_code(
            "RULE Emit:\nJUMP First\nBYTE 0xFF\n"
            "POINT First:\nBYTE 0x01\nJUMP Last\nBYTE 0xEE\n"
            "POINT Last:\nBYTE 0x02",
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 02"))

    def test_conditional_dispatch_inspects_and_destination_consumes(self):
        result = compile_code(
            TABLE
            + "RULE Emit:\nJUMPIF $T.name\nJUMP Register\n"
            "JUMPELIF IMM W8\nJUMP ByteValue\nJUMPELSE\nJUMP Wide\nJUMPEND\n"
            "BYTE 0xFF\n"
            "POINT Register:\nIFSLOT $T.name\nPUT ?value\nENDIFSLOT\nBYTE 0x01\n"
            "POINT ByteValue:\nIFSLOT IMM W8\nBYTE 0xB2\nPUT ?value\nENDIFSLOT\n"
            "POINT Wide:\nIFSLOT IMM W16\nBYTE 0xC3\nPUT ?value LE\nENDIFSLOT",
            "Emit RAX\nEmit 123\nEmit 4660",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("A1 01 B2 7B C3 34 12"))

    def test_inspection_without_jump_keeps_the_operand_for_ifslot(self):
        result = compile_code(
            "RULE Emit:\nJUMPIF IMM W8\nPUT ?value\n"
            "IFSLOT IMM W8\nPUT ?value\nENDIFSLOT\nJUMPEND\nBYTE 0xAA",
            "Emit 7",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("07 07 AA"))

    def test_jumpelse_does_not_consume_a_named_slot(self):
        result = compile_code(
            TABLE + "RULE Emit:\nJUMPIF $T.name\nJUMP Register\n"
            "JUMPELSE\nJUMP Fallback\nJUMPEND\n"
            "POINT Register:\nIFSLOT $T.name\nPUT ?value\nENDIFSLOT\n"
            "POINT Fallback:\nSLOT Tail\nPOINT Tail:\nBYTE 0xFF",
            "Emit Tail",
        )
        self.assertEqual(bytes(result.code.data), b"\xFF")

    def test_unmatched_inspection_leaves_operand_for_later_slot(self):
        result = compile_code(
            "RULE Emit:\nJUMPIF IMM W8\nBYTE 0xEE\nJUMPEND\nSLOT Tail\n"
            "POINT Tail:\nBYTE 0xA5",
            "Emit Tail",
        )
        self.assertEqual(bytes(result.code.data), b"\xA5")

    def test_inspection_alone_cannot_discard_an_operand(self):
        with self.assertRaisesRegex(FlatLangError, "slot 1 inesperado"):
            compile_code("RULE Emit:\nJUMPIF IMM W8\nPUT ?value\nJUMPEND", "Emit 7")

    def test_missing_operand_is_an_error_for_inspection(self):
        with self.assertRaisesRegex(FlatLangError, "falta el slot 1"):
            compile_code(
                "RULE Emit:\nJUMPIF IMM W8\nBYTE 0x01\n"
                "JUMPELSE\nBYTE 0x02\nJUMPEND",
                "Emit",
            )

    def test_jumpend_restores_outer_context_when_no_jump_is_taken(self):
        result = compile_code(
            TABLE + "RULE Emit:\nIFSLOT $T.name\n"
            "JUMPIF IMM W8\nPUT ?value\nJUMPEND\n"
            "PUT ?value\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT\nENDIFSLOT",
            "Emit RAX 7",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("07 A1 07"))

    def test_tail_jump_from_nested_conditions_drops_the_origin_contexts(self):
        result = compile_code(
            TABLE + "RULE Emit:\nIFSLOT $T.name\nPUT ?value\n"
            "JUMPIF IMM W8\nJUMP Narrow\nJUMPELIF IMM W16\nJUMP Wide\n"
            "JUMPEND\nENDIFSLOT\nBYTE 0xEE\n"
            "POINT Narrow:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT\n"
            "POINT Wide:\nIFSLOT IMM W16\nPUT ?value LE\nENDIFSLOT",
            "Emit RAX 0x1234",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("A1 34 12"))

    def test_points_can_dispatch_through_their_own_jump_blocks(self):
        result = compile_code(
            "RULE Emit:\nJUMP Dispatcher\nPOINT Dispatcher:\n"
            "JUMPIF IMM W8\nJUMP Value\nJUMPELSE\nJUMP Wide\nJUMPEND\n"
            "POINT Value:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT\n"
            "POINT Wide:\nIFSLOT IMM W16\nPUT ?value LE\nENDIFSLOT",
            "Emit 1\nEmit 256",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 00 01"))

    def test_replace_in_destination_uses_the_original_instruction_start(self):
        result = compile_code(
            "RULE Before:\nBYTE 0xCC\n"
            "RULE Emit:\nBYTE 0xFF\nJUMP Patch\nBYTE 0xEE\n"
            "POINT Patch:\nREPLACE 1 0 0\nBYTE 0xAA",
            "Before\nEmit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("CC 7F AA"))

    def test_replace_after_jump_also_works_on_unaligned_instructions(self):
        result = compile_code(
            "RULE Before:\nBIT 1\nRULE Emit:\nBYTE 0xFF\nJUMP Patch\n"
            "POINT Patch:\nREPLACE 1 0 0",
            "Before\nEmit",
        )
        self.assertEqual(result.code.bit_length, 9)
        self.assertEqual(bytes(result.code.data), bytes.fromhex("BF 80"))

    def test_logic_in_slot_point_returns_and_preserves_callers_context(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nSLOT P\nPUT ?value\n"
            "ENDIFSLOT\nBYTE 0xFF\n"
            "POINT P:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT",
            "Emit 1 P 2",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 02 01 FF"))

    def test_jump_inside_a_slot_point_abandons_the_slot_continuation(self):
        result = compile_code(
            "RULE Emit:\nBYTE 0x01\nSLOT Gateway\nBYTE 0xFF\n"
            "POINT Gateway:\nJUMP Destination\nBYTE 0xEE\n"
            "POINT Destination:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT",
            "Emit Gateway 7",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 07"))

    def test_nested_slot_points_restore_each_program_and_context(self):
        result = compile_code(
            "RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nSLOT Outer\n"
            "PUT ?value\nENDIFSLOT\n"
            "POINT Outer:\nIFSLOT IMM W8\nPUT ?value\nSLOT Inner\n"
            "PUT ?value\nENDIFSLOT\n"
            "POINT Inner:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT",
            "Emit 1 Outer 2 Inner 3",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 02 03 02 01"))

    def test_nonconsuming_cycles_are_reported(self):
        for points in (
            "POINT A:\nJUMP A",
            "POINT A:\nBYTE 0x01\nJUMP B\nPOINT B:\nJUMP A",
            "POINT A:\nJUMPIF IMM W8\nJUMP A\nJUMPEND",
        ):
            with self.subTest(points=points):
                with self.assertRaisesRegex(FlatLangError, "ciclo de JUMP"):
                    compile_code("RULE Emit:\nJUMP A\n" + points, "Emit 1")

    def test_cycles_that_consume_operands_can_finish(self):
        result = compile_code(
            "RULE Emit:\nJUMP Loop\nPOINT Loop:\n"
            "JUMPIF IMM W8\nJUMP Consume\nJUMPELSE\nJUMP Finish\nJUMPEND\n"
            "POINT Consume:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT\nJUMP Loop\n"
            "POINT Finish:\nSLOT Stop\nPOINT Stop:",
            "Emit 1 2 3 Stop",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("01 02 03"))

    def test_long_jump_chains_use_no_python_recursion(self):
        count = 1100
        source = "RULE Emit:\nJUMP P0\n"
        for index in range(count - 1):
            source += f"POINT P{index}:\nJUMP P{index + 1}\n"
        source += f"POINT P{count - 1}:\nBYTE 0xA5"
        result = compile_code(source, "Emit")
        self.assertEqual(bytes(result.code.data), b"\xA5")

    def test_nested_slot_points_use_an_explicit_stack(self):
        count = 1100
        source = "RULE Emit:\nSLOT P0\n"
        for index in range(count - 1):
            source += f"POINT P{index}:\nSLOT P{index + 1}\n"
        source += f"POINT P{count - 1}:\nBYTE 0xA5"
        code = "Emit " + " ".join(f"P{index}" for index in range(count))
        result = compile_code(source, code)
        self.assertEqual(bytes(result.code.data), b"\xA5")

    def test_unconsumed_operands_still_fail_after_a_point_finishes(self):
        with self.assertRaisesRegex(FlatLangError, "slot 1 inesperado"):
            compile_code("RULE Emit:\nJUMP P\nPOINT P:\nBYTE 0x01", "Emit RAX")

    def test_jump_requires_a_defined_point_even_in_an_unselected_branch(self):
        for body in ("JUMP Missing", "JUMP Emit", "JUMPIF IMM W8\nJUMP Missing\nJUMPEND"):
            with self.subTest(body=body):
                with self.assertRaisesRegex(FlatLangError, "punto no definido"):
                    compile_code("RULE Emit:\n" + body, "")

    def test_point_still_cannot_start_a_code_instruction(self):
        with self.assertRaisesRegex(FlatLangError, "regla no definida: P"):
            compile_code("POINT P:\nBYTE 0x01", "P")

    def test_invalid_jump_syntax_and_mixed_blocks_are_rejected(self):
        bodies = (
            "JUMP", "JUMP P P", "JUMP 123", "JUMPIF", "JUMPIF IMM",
            "JUMPIF IMM 000000\nJUMPEND", "JUMPELIF IMM W8", "JUMPELSE", "JUMPEND",
            "JUMPIF IMM W8", "JUMPIF IMM W8\nJUMPEND P",
            "JUMPIF IMM W8\nJUMPELSE P\nJUMPEND",
            "JUMPIF IMM W8\nJUMPELSE\nJUMPELSE\nJUMPEND",
            "JUMPIF IMM W8\nJUMPELSE\nJUMPELIF IMM W16\nJUMPEND",
            "JUMPIF IMM W8\nENDIFSLOT", "IFSLOT IMM W8\nJUMPEND",
            "JUMPIF IMM W8\nELIFSLOT IMM W16\nJUMPEND",
            "IFSLOT IMM W8\nJUMPELIF IMM W16\nENDIFSLOT",
        )
        for body in bodies:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FlatLangError, "ORCH.flang"):
                    compile_code("POINT P:\nRULE Emit:\n" + body, "")

    def test_jump_requires_a_rule_or_point_body(self):
        for source in ("JUMP P\nPOINT P:", "JUMPIF IMM W8\nJUMPEND"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(FlatLangError, "solo se permite dentro de RULE o POINT"):
                    compile_code(source, "")


if __name__ == "__main__":
    unittest.main()
