"""Mensajes explícitos del orquestador y su impresión mediante printf de C."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core import FlatLangError, ForcedError, compile_sources
from tests.support import copy_project, run_project_cli


CORE = "DEFINE W8 0x00\nEMISOR BYTE W8"


def compile_code(orch: str, code: str):
    return compile_sources([], CORE.splitlines(), orch.splitlines(), code.splitlines())


class FErrorTests(unittest.TestCase):
    def test_reached_ferror_aborts_before_other_operations_or_code_lines(self):
        with self.assertRaises(ForcedError) as raised:
            compile_code(
                'RULE Fail:\nFERROR "mi error"\nREPLACE 1 99 0',
                "Fail\nMissing",
            )
        self.assertEqual(raised.exception.message, "mi error")
        self.assertEqual(raised.exception.code_line, 1)
        self.assertEqual(raised.exception.orch_line, 2)

    def test_api_preserves_locations_without_printing(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            with self.assertRaises(ForcedError) as raised:
                compile_code('; comentario\nRULE Fail:\nFERROR "mi error"', "; comentario\n\nFail")
        error = raised.exception
        self.assertIsInstance(error, FlatLangError)
        self.assertEqual(error.code_line, 3)
        self.assertEqual(error.orch_line, 3)
        self.assertIn("CODE.flang, línea 3", str(error))
        self.assertIn("ORCH, línea 3", str(error))
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")

    def test_unused_rule_and_unselected_branch_do_not_raise_ferror(self):
        result = compile_code(
            'RULE Unused:\nFERROR "sin usar"\n'
            'RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nELSESLOT\n'
            'FERROR "no es un inmediato"\nENDIFSLOT',
            "Emit 7",
        )
        self.assertEqual(bytes(result.code.data), b"\x07")

    def test_selected_else_reports_message_even_after_consuming_last_operand(self):
        with self.assertRaisesRegex(ForcedError, "no es un inmediato"):
            compile_code(
                'RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nELSESLOT\n'
                'FERROR "no es un inmediato"\nENDIFSLOT',
                "Emit Other",
            )

    def test_jumpelse_can_report_a_custom_error_for_an_unsupported_operand(self):
        with self.assertRaisesRegex(ForcedError, "operando no admitido"):
            compile_code(
                'RULE Emit:\nJUMPIF IMM W8\nJUMP Value\nJUMPELSE\n'
                'FERROR "operando no admitido"\nJUMPEND\n'
                'POINT Value:\nIFSLOT IMM W8\nPUT ?value\nENDIFSLOT',
                "Emit 256",
            )

    def test_jump_can_reach_an_error_point(self):
        with self.assertRaises(ForcedError) as raised:
            compile_code(
                'RULE Emit:\nJUMP Error\nPOINT Error:\nFERROR "desde POINT"',
                "Emit",
            )
        self.assertEqual(raised.exception.message, "desde POINT")
        self.assertEqual(raised.exception.orch_line, 4)

    def test_ferror_in_a_slot_point_aborts_the_caller(self):
        with self.assertRaisesRegex(ForcedError, "desde SLOT"):
            compile_code(
                'RULE Emit:\nSLOT Check\nBYTE 0xFF\n'
                'POINT Check:\nFERROR "desde SLOT"',
                "Emit Check",
            )

    def test_ferror_after_an_unconditional_jump_is_not_executed(self):
        result = compile_code(
            'RULE Emit:\nJUMP Done\nFERROR "inalcanzable"\n'
            'POINT Done:\nBYTE 0xA5',
            "Emit",
        )
        self.assertEqual(bytes(result.code.data), b"\xA5")

    def test_semicolon_and_percent_tokens_are_literal_message_data(self):
        with self.assertRaises(ForcedError) as raised:
            compile_code(
                'RULE Fail:\nFERROR "error; 100% %s %d" ; comentario exterior',
                "Fail",
            )
        self.assertEqual(raised.exception.message, "error; 100% %s %d")

    def test_quotes_backslashes_and_c_escapes_are_decoded(self):
        with self.assertRaises(ForcedError) as raised:
            compile_code(
                'RULE Fail:\nFERROR "a\\"b\\\\c\\n\\t\\r"',
                "Fail",
            )
        self.assertEqual(raised.exception.message, 'a"b\\c\n\t\r')

    def test_empty_and_unicode_messages_are_diagnostics(self):
        for message in ("", "Error de tamaño Ñ", "Precio €"):
            with self.subTest(message=message):
                with self.assertRaises(ForcedError) as raised:
                    compile_code(f'RULE Fail:\nFERROR "{message}"', "Fail")
                self.assertEqual(raised.exception.message, message)

    def test_malformed_literal_is_rejected_even_when_rule_is_unused(self):
        for statement in (
            "FERROR", "FERROR message", "FERROR 'message'", 'FERROR "sin cierre',
            'FERROR "a" extra', 'FERROR "a" "b"', 'FERROR "a\\q"',
            'FERROR "a\x00b"', 'FERROR "a\\0b"',
        ):
            with self.subTest(statement=statement):
                with self.assertRaises(FlatLangError) as raised:
                    compile_code("RULE Unused:\n" + statement, "")
                self.assertNotIsInstance(raised.exception, ForcedError)

    def test_ferror_requires_a_rule_or_point_body(self):
        with self.assertRaisesRegex(FlatLangError, "solo se permite dentro de RULE o POINT"):
            compile_code('FERROR "fuera de un bloque"', "")


class FErrorCliTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="FlatLang FERROR ")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.linker = copy_project(self.directory / "project")
        self.output = self.directory / "output.bin"

    def write_error(self, message_source: str):
        (self.linker.parent / "orquestador.flang").write_text(
            f"RULE Fail:\nFERROR {message_source}", encoding="utf-8"
        )
        (self.linker.parent / "code.flang").write_text("Fail\n", encoding="utf-8")

    def test_native_printf_prints_error_and_process_returns_failure(self):
        self.write_error('"mi error"')
        result = run_project_cli(self.linker, "-o", self.output, cwd=self.directory)
        self.assertEqual(result.returncode, 1)
        self.assertIn("mi error", result.stdout)
        self.assertIn("CODE.flang, línea 1", result.stdout)
        self.assertIn("ORCH, línea 2", result.stdout)
        self.assertTrue(result.stdout.endswith("\n"))
        self.assertEqual(result.stderr, "")
        self.assertFalse(self.output.exists())

    def test_error_preserves_an_existing_binary(self):
        self.write_error('"mi error"')
        self.output.write_bytes(b"previous build")
        result = run_project_cli(self.linker, "-o", self.output, cwd=self.directory)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.output.read_bytes(), b"previous build")

    def test_printf_treats_percent_formats_as_literal_message_data(self):
        self.write_error('"100% %s %d %n Ñ"')
        result = run_project_cli(self.linker, "-o", self.output, cwd=self.directory)
        self.assertEqual(result.returncode, 1)
        self.assertIn("100% %s %d %n Ñ", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_unselected_error_produces_normal_binary(self):
        (self.linker.parent / "orquestador.flang").write_text(
            'RULE Emit:\nIFSLOT IMM W8\nPUT ?value\nELSESLOT\n'
            'FERROR "no es un inmediato"\nENDIFSLOT', encoding="utf-8",
        )
        (self.linker.parent / "data.flang").write_text("", encoding="utf-8")
        (self.linker.parent / "code.flang").write_text("Emit 7\n", encoding="utf-8")
        result = run_project_cli(self.linker, "-o", self.output, cwd=self.directory)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("FERROR:", result.stdout)
        self.assertNotIn("no es un inmediato", result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.output.read_bytes(), b"\x07")
