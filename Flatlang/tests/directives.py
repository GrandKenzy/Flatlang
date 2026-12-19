"""Compile-time ORCH directive tests against the C executable and API only."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from parity import NativeCompiler


class DirectiveTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="directives-ñ-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.cwd = self.root / "working directory"
        self.cwd.mkdir()
        self.sources = {"DATA": "", "CORE": "EMISOR BYTE 00000000",
                        "ORCH": "RULE Emit:\nBYTE 0xA5", "CODE": "Emit"}
        self.output = self.root / "result.bin"
        self.created = self.cwd / "test.bin"

    def invoke(self, *, manifest_extra=""):
        manifest = []
        for role, source in self.sources.items():
            name = role.lower() + ".flang"
            (self.project / name).write_text(source, encoding="utf-8")
            manifest.append(f"{role} {name}")
        linker = self.project / "linker"
        linker.write_text("\n".join(manifest) + "\n" + manifest_extra, encoding="utf-8")
        return subprocess.run([str(EXECUTABLE), str(linker), "-o", str(self.output)],
                              cwd=self.cwd, capture_output=True, text=True,
                              encoding="utf-8", timeout=15)

    def assert_success(self, process, expected=b"\xA5"):
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(self.output.read_bytes(), expected)

    def test_creates_empty_file_in_cwd_without_changing_binary(self):
        self.sources["ORCH"] = "#TEST\n" + self.sources["ORCH"]
        self.assert_success(self.invoke())
        self.assertEqual(self.created.read_bytes(), b"")
        self.assertFalse((self.project / "test.bin").exists())

    def test_directive_only_orch_emits_zero_bits(self):
        self.sources["ORCH"], self.sources["CODE"] = "#TEST", ""
        self.assert_success(self.invoke(), b"")
        self.assertEqual(self.created.read_bytes(), b"")

    def test_test2_calls_its_own_native_implementation(self):
        self.sources["ORCH"] = "#TEST2\n" + self.sources["ORCH"]
        self.assert_success(self.invoke())
        self.assertEqual((self.cwd / "test2.bin").read_bytes(), b"")
        self.assertFalse(self.created.exists())

    def test_multiple_natives_do_not_emit_instructions(self):
        self.sources["ORCH"] = "#TEST\n#TEST2\n#TEST2\n" + self.sources["ORCH"]
        self.assert_success(self.invoke())
        self.assertEqual(self.created.read_bytes(), b"")
        self.assertEqual((self.cwd / "test2.bin").read_bytes(), b"")

    def test_test2_rejects_arguments_before_execution(self):
        self.sources["ORCH"] = "#TEST2 1"
        self.assertEqual(self.invoke().returncode, 1)
        self.assertFalse((self.cwd / "test2.bin").exists())

    def test_works_through_api_without_linker(self):
        native = NativeCompiler(LIBRARY)
        previous = Path.cwd()
        try:
            os.chdir(self.cwd)
            result = native.compile(["", "", "#TEST", ""], self.project)
        finally:
            os.chdir(previous)
        self.assertEqual(result[0:3], (0, b"", 0))
        self.assertEqual(self.created.read_bytes(), b"")

    def test_unused_rule_still_executes_directive(self):
        self.sources["ORCH"] = "RULE Unused:\n#TEST\nBYTE 0xFF"
        self.sources["CODE"] = ""
        self.assert_success(self.invoke(), b"")
        self.assertTrue(self.created.is_file())

    def test_unused_point_still_executes_directive(self):
        self.sources["ORCH"] = "POINT Unused:\n#TEST\nBYTE 0xFF"
        self.sources["CODE"] = ""
        self.assert_success(self.invoke(), b"")
        self.assertTrue(self.created.is_file())

    def test_runtime_branch_does_not_control_directive(self):
        self.sources["ORCH"] = ("RULE Emit:\nIFSLOT IMM 00000000\n#TEST\nBYTE 0x01\n"
                                "ELSESLOT\nBYTE 0x02\nENDIFSLOT")
        self.sources["CODE"] = "Emit 256"
        self.assert_success(self.invoke(), b"\x02")
        self.assertTrue(self.created.is_file())

    def test_inside_rule_does_not_terminate_or_enter_program(self):
        self.sources["ORCH"] = "RULE Emit:\nBYTE 0x12\n#TEST\nBYTE 0x34"
        self.sources["CODE"] = "Emit\nEmit"
        self.assert_success(self.invoke(), b"\x12\x34\x12\x34")
        self.assertEqual(self.created.read_bytes(), b"")

    def test_directive_does_not_change_table_parser_state(self):
        self.sources["ORCH"] = ("@TABLE T\n#TEST\n| name | bits |\n| X | 0xA5 |\n#TEST\n@END\n"
                                "RULE Emit:\nIFSLOT $T.name\nPUT ?bits\nENDIFSLOT")
        self.sources["CODE"] = "Emit X"
        self.assert_success(self.invoke())
        self.assertTrue(self.created.is_file())

    def test_indentation_comment_and_repetition(self):
        self.sources["ORCH"] = " \t#TEST ; comentario\n#TEST\n" + self.sources["ORCH"]
        self.assert_success(self.invoke())
        self.assertEqual(self.created.read_bytes(), b"")

    def test_existing_file_is_preserved(self):
        self.created.write_bytes(b"previous content")
        self.sources["ORCH"] = "#TEST\n#TEST\n" + self.sources["ORCH"]
        self.assert_success(self.invoke())
        self.assertEqual(self.created.read_bytes(), b"previous content")

    def test_other_sources_reject_directives(self):
        for role in ("DATA", "CORE", "CODE"):
            previous = self.sources[role]
            self.sources[role] = "#TEST"
            with self.subTest(role=role):
                result = self.invoke()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(self.created.exists())
            self.sources[role] = previous
        result = self.invoke(manifest_extra="#TEST\n")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.created.exists())

    def test_unknown_or_malformed_directive_fails_before_creation(self):
        for line in ("#UNKNOWN", "#TEST 1", '#TEST "text"', "#test", "# TEST"):
            self.sources["ORCH"] = line
            with self.subTest(line=line):
                result = self.invoke()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("ORCH.flang, línea 1", result.stderr)
                self.assertFalse(self.created.exists())

    def test_strings_and_comments_keep_hash_literal(self):
        self.sources["DATA"] = 'TEXT ' + "0" * 40 + ' = "#TEST"\nPUSH TEXT'
        self.sources["ORCH"] = "; #TEST\n" + self.sources["ORCH"]
        self.assert_success(self.invoke(), b"#TEST\xA5")
        self.assertFalse(self.created.exists())
        self.sources["ORCH"] = 'RULE Emit:\nFERROR "#TEST"'
        self.assertEqual(self.invoke().returncode, 1)
        self.assertFalse(self.created.exists())

    def test_fmem_generator_rejects_directive(self):
        for source in ("#TEST", "@TABLE T\n| key |\n#TEST\n@END"):
            tables = self.project / "tables.flang"
            tables.write_text(source, encoding="utf-8")
            result = subprocess.run([str(EXECUTABLE), "--build-mem", str(tables),
                                     "-o", str(self.root / "out.fmem")], cwd=self.cwd,
                                    capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(self.created.exists())
            self.assertFalse((self.root / "out.fmem").exists())

    def test_file_creation_failure_is_compile_error(self):
        self.created.mkdir()
        self.sources["ORCH"] = "\n#TEST"
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertIn("ORCH.flang, línea 2", result.stderr)
        self.assertIn("test.bin", result.stderr)
        self.assertFalse(self.output.exists())

    def test_effect_happens_before_code_error(self):
        self.sources["ORCH"] = "#TEST\n" + self.sources["ORCH"]
        self.sources["CODE"] = "Undefined"
        self.assertEqual(self.invoke().returncode, 1)
        self.assertTrue(self.created.is_file())
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    EXECUTABLE, LIBRARY = args.executable.resolve(), args.library.resolve()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
