"""Table package generation, loading, dependencies and literal semantics."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core import compile_sources
from core.errors import FlatLangError
from core.fmem_format import HEADER, TABLE, U64
from core.fmem_reader import PackedTable, decode_memory
from core.fmem_writer import build_memory
from main import link_project
from tests.fmem_fixture import CODE, CORE, EXPECTED, EXPECTED_BITS, RULES, TABLES_A, TABLES_B, write_project
from tests.support import run_project_cli


class MemoryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="FlatLang FMEM ñ ")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.a, self.b = self.folder / "tablas uno.flang", self.folder / "tablas dos.flang"
        self.a.write_text(TABLES_A, encoding="utf-8")
        self.b.write_text(TABLES_B, encoding="utf-8")
        self.package = build_memory([self.a, self.b])
        self.memory = self.folder / "paquete ; ñ.fmem"
        self.memory.write_bytes(self.package)

    def compile(self, orch, code=CODE):
        return compile_sources([], CORE.splitlines(), orch.splitlines(), code.splitlines(), base_dir=self.folder)

    def test_package_is_deterministic_and_starts_with_versioned_header(self):
        self.assertEqual(self.package, build_memory([self.a, self.b]))
        self.assertEqual(self.package[:8], b"FLMEM\0\r\n")
        self.assertEqual(U64.unpack_from(self.package, 16)[0], len(self.package))

    def test_packaged_and_inline_tables_match_independent_golden(self):
        for orch in (TABLES_A + TABLES_B + RULES, 'LMEM "paquete ; ñ.fmem"\n' + RULES):
            result = self.compile(orch)
            self.assertEqual(result.binary().data, EXPECTED)
            self.assertEqual(result.binary().bit_length, EXPECTED_BITS)

    def test_loaded_tables_are_views_with_prepared_indexes_and_shared_storage(self):
        tables = decode_memory(self.package)
        self.assertTrue(all(isinstance(table, PackedTable) for table in tables))
        self.assertTrue(all(table.package is tables[0].package for table in tables))
        self.assertIs(tables[0].package.data, self.package)
        self.assertEqual(tables[0].match_row(0, "RAX"), 0)
        self.assertEqual(tables[0].match_row(0, "Missing"), -1)
        self.assertEqual(tables[0].pattern(0, 1).data.tobytes(), b"\x12\x34")
        self.assertEqual(len(tables[-1].rows), 0)
        self.assertEqual(tables[-1].match_row(0, "X"), -1)

    def test_multiple_packages_and_inline_table_can_mix(self):
        self.memory.write_bytes(build_memory([self.a]))
        (self.folder / "extra.fmem").write_bytes(build_memory([self.b]))
        result = self.compile('LMEM "paquete ; ñ.fmem"\nLMEM "extra.fmem"\n'
                              "@TABLE Inline\n| key | bits |\n| Z | 0 |\n@END\n" + RULES)
        self.assertEqual(result.binary().data, EXPECTED)
        self.assertEqual([table.name for table in result.tables.tables],
                         ["Registers", "Small", "Extra", "Empty", "Inline"])

    def test_forward_reference_to_loaded_table(self):
        result = self.compile(RULES + 'LMEM "paquete ; ñ.fmem"\n')
        self.assertEqual(result.binary().data, EXPECTED)

    def test_relative_paths_are_from_orch_and_dependencies_are_protected(self):
        project = self.folder / "project"
        linker = write_project(project, 'LMEM "../paquete.fmem"\n' + RULES)
        package = project / "paquete.fmem"
        package.write_bytes(self.package)
        result, dependencies = link_project(linker)
        self.assertEqual(result.binary().data, EXPECTED)
        self.assertIn(package.resolve(), dependencies)
        cli = run_project_cli(linker, "-o", package, cwd=self.folder)
        self.assertEqual(cli.returncode, 2, cli.stderr)
        self.assertEqual(package.read_bytes(), self.package)

    def test_repeated_package_and_conflicting_inline_table_fail(self):
        for orch in ('LMEM "paquete ; ñ.fmem"\nLMEM "paquete ; ñ.fmem"',
                     TABLES_A + 'LMEM "paquete ; ñ.fmem"'):
            with self.subTest(orch=orch), self.assertRaises(FlatLangError):
                self.compile(orch, "")

    def test_invalid_lmem_syntax_or_missing_file_fails(self):
        for text in ('LMEM', 'LMEM ""', 'LMEM missing', 'LMEM "x" extra',
                     'LMEM "x', 'LMEM "bad\\q"', 'LMEM "missing.fmem"'):
            with self.subTest(text=text), self.assertRaises(FlatLangError):
                self.compile(text, "")

    def test_word_payload_is_rejected_when_put_executes(self):
        with self.assertRaises(FlatLangError):
            self.compile('LMEM "paquete ; ñ.fmem"\n' + RULES, "Raw word")

    def test_empty_package_and_empty_source_are_valid(self):
        empty = self.folder / "empty.flang"
        empty.write_text("", encoding="utf-8")
        package = build_memory([empty])
        self.assertEqual(len(package), HEADER.size)
        self.assertEqual(decode_memory(package), [])
        with self.assertRaises(FlatLangError):
            build_memory([])

    def test_mutable_input_is_snapshotted_before_exposing_read_only_views(self):
        mutable = bytearray(self.package)
        tables = decode_memory(mutable)
        mutable[:] = b"\0" * len(mutable)
        self.assertEqual(tables[0].match_row(0, "RAX"), 0)
        self.assertIsInstance(tables[0].package.data, bytes)

    def test_generator_rejects_logic_and_lmem_without_executing(self):
        for text in ('RULE Run:\nFERROR "never execute"', 'LMEM "paquete ; ñ.fmem"',
                     "POINT X:", "PUSH X", "DEFINE X 0"):
            self.a.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(FlatLangError):
                build_memory([self.a])

    def test_generator_rejects_unclosed_and_duplicate_tables_across_sources(self):
        for text in ("@TABLE T\n| key |\n", TABLES_A):
            self.b.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(FlatLangError):
                build_memory([self.a, self.b])

    def test_header_and_cell_corruption_are_rejected(self):
        corruptions = [b"", self.package[:-1], b"WRONG\0\r\n" + self.package[8:]]
        for offset, value in ((8, 2), (24, 2**64 - 1), (40, 0), (56, 1)):
            damaged = bytearray(self.package)
            U64.pack_into(damaged, offset, value)
            corruptions.append(damaged)
        table_offset = U64.unpack_from(self.package, 48)[0]
        cells = TABLE.unpack_from(self.package, table_offset)[4]
        damaged = bytearray(self.package)
        U64.pack_into(damaged, cells, 2**64 - 1)
        corruptions.append(damaged)
        for damaged in corruptions:
            with self.subTest(length=len(damaged)), self.assertRaises(FlatLangError):
                decode_memory(damaged)

    def test_cli_generates_identical_package_from_multiple_sources(self):
        output = self.folder / "salida.fmem"
        cli = run_project_cli(self.a, self.b, "--build-mem", "-o", output, cwd=self.folder)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertEqual(output.read_bytes(), self.package)

    def test_cli_generator_preserves_sources_and_previous_output_on_error(self):
        output = self.folder / "salida.fmem"
        output.write_bytes(b"previous")
        self.a.write_text('RULE Run:\nFERROR "never execute"', encoding="utf-8")
        cli = run_project_cli(self.a, "--build-mem", "-o", output, cwd=self.folder)
        self.assertEqual(cli.returncode, 1, cli.stderr)
        self.assertEqual(output.read_bytes(), b"previous")
        before = self.b.read_bytes()
        cli = run_project_cli(self.b, "--build-mem", "-o", self.b, cwd=self.folder)
        self.assertEqual(cli.returncode, 2, cli.stderr)
        self.assertEqual(self.b.read_bytes(), before)
