"""CLI de V1 ejecutada en procesos separados y sobre proyectos temporales."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.support import INPUT_NAMES, copy_project, expected_project, run_project_cli


class V1CliTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="FlatLang V1 ")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.project = self.directory / "project with spaces"
        self.linker = copy_project(self.project)
        self.working_directory = self.directory / "outside project"
        self.working_directory.mkdir()
        self.originals = {name: (self.project / name).read_bytes() for name in INPUT_NAMES}

    def run_cli(self, *arguments, linker=None):
        return run_project_cli(
            linker or self.linker, *arguments, cwd=self.working_directory,
        )

    def assert_inputs_unchanged(self):
        for name, original in self.originals.items():
            self.assertEqual((self.project / name).read_bytes(), original)

    def test_cli_writes_golden_output_to_a_path_with_spaces(self):
        output = self.directory / "result with spaces.bin"
        result = self.run_cli("-o", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(output.read_bytes(), bytes.fromhex(expected_project()["binary_hex"]))
        self.assertIn("24 bits de DATA", result.stdout)
        self.assertIn("65 bits de CODE", result.stdout)
        self.assertIn("12 bytes escritos", result.stdout)
        self.assert_inputs_unchanged()

    def test_default_output_is_created_beside_linker(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.project / "flang.bin").read_bytes(),
            bytes.fromhex(expected_project()["binary_hex"]),
        )
        self.assertFalse((self.working_directory / "flang.bin").exists())
        self.assert_inputs_unchanged()

    def test_each_project_input_is_protected_from_output_overwrite(self):
        for name in INPUT_NAMES:
            with self.subTest(name=name):
                result = self.run_cli("--output", self.project / name)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("binario de salida debe ser distinto", result.stderr)
                self.assert_inputs_unchanged()

    def test_normalized_alias_of_an_input_is_protected(self):
        (self.project / "alias").mkdir()
        alias = self.project / "alias" / ".." / "core.flang"
        result = self.run_cli("-o", alias)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assert_inputs_unchanged()

    def test_compile_error_preserves_an_existing_output(self):
        output = self.directory / "previous.bin"
        output.write_bytes(b"previous successful build")
        (self.project / "code.flang").write_text("Emit RAX\n", encoding="utf-8")
        result = self.run_cli("-o", output)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("CODE.flang, línea 1", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(output.read_bytes(), b"previous successful build")

    def test_compile_error_does_not_create_an_output(self):
        output = self.directory / "absent.bin"
        (self.project / "code.flang").write_text("Unknown\n", encoding="utf-8")
        result = self.run_cli("-o", output)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(output.exists())
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_source_file_is_reported_cleanly(self):
        (self.project / "data.flang").unlink()
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.project / "flang.bin").exists())

    def test_missing_linker_is_reported_cleanly(self):
        result = self.run_cli(linker=self.directory / "missing linker")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_utf8_source_is_reported_without_a_python_traceback(self):
        (self.project / "core.flang").write_bytes(b"\xFF")
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.project / "flang.bin").exists())

    def test_invalid_utf8_linker_is_reported_without_a_python_traceback(self):
        self.linker.write_bytes(b"\xFF")
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_nonconsuming_jump_cycle_fails_instead_of_hanging(self):
        (self.project / "orquestador.flang").write_text(
            "RULE Emit:\nJUMP Loop\nPOINT Loop:\nJUMP Loop", encoding="utf-8"
        )
        (self.project / "code.flang").write_text("Emit\n", encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("ciclo de JUMP", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.project / "flang.bin").exists())

    def test_empty_sources_produce_an_empty_binary(self):
        for name in INPUT_NAMES[1:]:
            (self.project / name).write_text("", encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.project / "flang.bin").read_bytes(), b"")

    def test_invalid_output_directory_is_reported_without_touching_inputs(self):
        result = self.run_cli("-o", self.directory / "missing parent" / "out.bin")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assert_inputs_unchanged()
