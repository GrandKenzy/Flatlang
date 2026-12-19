"""RIF syntax tests and integration with FlatLang's actual FMEM writer/reader."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class BlockTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="rif-blocks-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "working directory \u00f1"
        self.root.mkdir()
        self.input = self.root / "entrada con espacios \u00f1.rif"
        self.build = self.root / "rif_flang_build_temp"
        self.package = self.build / "bloques.fmem"

    def run_command(self, *arguments):
        return subprocess.run([str(arg) for arg in arguments], cwd=self.root,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=30)

    def invoke(self, source):
        self.input.write_bytes(source.encode("utf-8") if isinstance(source, str) else source)
        return self.run_command(RIF, self.input)

    def assert_success(self, process):
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, "Hello\n")
        self.assertTrue(self.package.is_file())
        self.assertEqual((self.build / "orchestator.flang").read_text(encoding="utf-8"),
                         'LMEM "bloques.fmem"\n')

    def assert_failure(self, process):
        self.assertEqual(process.returncode, 1, process.stdout + process.stderr)
        self.assertTrue(process.stderr)
        self.assertNotIn("Hello", process.stdout)
        self.assertFalse(self.package.exists())

    def assert_same_package(self, table_source):
        reference = self.root / "expected.flang"
        reference.write_text(table_source + "\n@DTABLE Sintaxis\n| nombre | id |\n"
                             "| default | 00000000 |\n@END\n", encoding="utf-8")
        output = self.root / "expected.fmem"
        process = self.run_command(FLATLANG, "--build-mem", reference, "-o", output)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(self.package.read_bytes(), output.read_bytes())

    def compile_generated(self, rules, code):
        orch = self.build / "orchestator.flang"
        orch.write_text('LMEM "bloques.fmem"\n' + rules, encoding="utf-8")
        (self.build / "code.flang").write_text(code, encoding="utf-8")
        (self.build / "core.flang").write_text("EMISOR BYTE 00000000\n", encoding="utf-8")
        output = self.root / "output.bin"
        process = self.run_command(FLATLANG, self.build / "linker", "-o", output)
        self.assertEqual(process.returncode, 0, process.stderr)
        return output.read_bytes(), process

    def test_named_blocks_match_flatlang_packages_exactly(self):
        source = ("@block config:\n enabled 00000001\n mode fast\n@blockend\n"
                  "@block opcodes:\n nop 0x90\n ret 0xC3\n@blockend\n")
        self.assert_success(self.invoke(source))
        self.assert_same_package(
            "@TABLE config\n| dato | valor |\n| enabled | 00000001 |\n| mode | fast |\n@END\n"
            "@TABLE opcodes\n| dato | valor |\n| nop | 0x90 |\n| ret | 0xC3 |\n@END\n")
        manifest = (self.build / "linker").read_text(encoding="utf-8").splitlines()
        self.assertEqual(manifest[:4], ["DATA data.flang", "CORE core.flang",
                                       "ORCH orchestator.flang", "CODE code.flang"])
        self.assertTrue(manifest[4].startswith('DIRECTIVE "'))
        self.assertTrue(manifest[4].endswith('/directives/rifdir.h" RIF'))
        self.assertEqual(self.input.read_text(encoding="utf-8"), source)

    def test_every_row_is_data_including_dato_valor(self):
        self.assert_success(self.invoke("@block config:\ndato valor\n@blockend"))
        self.assert_same_package("@TABLE config\n| dato | valor |\n| dato | valor |\n@END\n")

    def test_lmem_queries_multiple_tables_and_directives(self):
        self.assert_success(self.invoke(
            "@block config:\nflag 00000001\n@blockend\n@block opcodes:\nnop 0x90\n@blockend"))
        binary, process = self.compile_generated(
            "#RIF hello\n"
            "RULE Config:\nIFSLOT $config.dato\nPUT ?valor\nENDIFSLOT\n"
            "RULE Opcode:\nIFSLOT $opcodes.dato\nPUT ?valor\nENDIFSLOT\n",
            "Config flag\nOpcode nop\n")
        self.assertEqual(binary, b"\x01\x90")
        self.assertEqual(process.stdout.count("Hola, soy RIF"), 1)

    def test_duplicate_keys_keep_order_and_first_match(self):
        self.assert_success(self.invoke("@block config:\nx 0xA5\nx 0x5A\n@blockend"))
        self.assert_same_package("@TABLE config\n| dato | valor |\n| x | 0xA5 |\n| x | 0x5A |\n@END")
        binary, _ = self.compile_generated(
            "RULE Emit:\nIFSLOT $config.dato\nPUT ?valor\nENDIFSLOT", "Emit x")
        self.assertEqual(binary, b"\xa5")

    def test_binary_width_is_preserved(self):
        self.assert_success(self.invoke("@block config:\nx 00101\n@blockend"))
        binary, process = self.compile_generated(
            "RULE Emit:\nIFSLOT $config.dato\nPUT ?valor\nENDIFSLOT", "Emit x")
        self.assertEqual(binary, b"\x28")
        self.assertIn("5 bits de CODE", process.stdout)

    def test_words_can_be_queried_as_words(self):
        self.assert_success(self.invoke("@block config:\nmode fast\n@blockend"))
        binary, _ = self.compile_generated(
            "RULE Emit:\nIFSLOT $config.valor\nBYTE 0xA5\nENDIFSLOT", "Emit fast")
        self.assertEqual(binary, b"\xa5")

    def test_empty_block(self):
        self.assert_success(self.invoke("@block Empty:\n\n@blockend"))
        self.assert_same_package("@TABLE Empty\n| dato | valor |\n@END")

    def test_empty_source(self):
        self.assert_success(self.invoke(""))
        self.assert_same_package("")
        self.assertEqual(int.from_bytes(self.package.read_bytes()[8:16], "little"), 2)
        binary, _ = self.compile_generated(
            "#RIF SETSTACK 60\nRULE Select:\nIFSLOT $Sintaxis.nombre\n"
            "PUT ?id\nSET ?id 1\nPUT ?id\nENDIFSLOT", "Select default")
        self.assertEqual(binary, b"\x00\x01")

    def test_bom_tabs_and_line_endings(self):
        self.assert_success(self.invoke(
            "\ufeff \r\n\t@block Config_2:\r\n\tkey\t0xA5\r\n\t@blockend\r\n"))
        self.assert_same_package("@TABLE Config_2\n| dato | valor |\n| key | 0xA5 |\n@END")

    def test_structural_errors_include_original_line(self):
        cases = [
            ("@block config\n@blockend", 1),
            ("@block :\n@blockend", 1),
            ("@block 2config:\n@blockend", 1),
            ("@block bad-name:\n@blockend", 1),
            ("@block config: extra\n@blockend", 1),
            ("@blockend", 1),
            ("stray data", 1),
            ("\n@block config:\nx 0xA5", 2),
            ("@block config:\n@block nested:\n@blockend\n@blockend", 2),
            ("@block config:\nx\n@blockend", 2),
            ("@block config:\nx y z\n@blockend", 2),
            ("@block config:\n@endblock", 2),
            ("@block config:\nx a\x00b\n@blockend", 2),
        ]
        for source, line in cases:
            with self.subTest(source=source):
                process = self.invoke(source)
                self.assert_failure(process)
                self.assertIn(f"{self.input}:{line}:", process.stderr)

    def test_duplicate_block_names_use_flatlang_validation(self):
        process = self.invoke("@block config:\n@blockend\n@block config:\n@blockend")
        self.assert_failure(process)
        self.assertIn("tabla repetida: config", process.stderr)

    def test_syntax_table_is_reserved_and_blocks_stay_read_only(self):
        self.assert_failure(self.invoke("@block Sintaxis:\n@blockend"))
        self.assert_success(self.invoke("@block config:\nx 00000000\n@blockend"))
        binary, _ = self.compile_generated(
            "RULE Change:\nIFSLOT $Sintaxis.nombre\nSET ?id 0xB\nPUT ?id\nENDIFSLOT\n"
            "RULE Read:\nIFSLOT $config.dato\nPUT ?valor\nENDIFSLOT", "Change default\nRead x")
        self.assertEqual(binary, b"\x0b\x00")

    def test_invalid_stacks_fail_before_emission(self):
        self.assert_success(self.invoke(""))
        for args in ("", "0", "-1", '"60"', "60 61", "1.5", "18446744073709551615",
                     "18446744073709551616", "1\n#RIF SETSTACK 2"):
            with self.subTest(args=args):
                (self.build / "orchestator.flang").write_text("#RIF SETSTACK " + args,
                                                              encoding="utf-8")
                output = self.root / "failed.bin"
                process = self.run_command(FLATLANG, self.build / "linker", "-o", output)
                self.assertEqual(process.returncode, 1, process.stderr)
                self.assertFalse(output.exists())

    def test_invalid_cells_use_flatlang_validation(self):
        for value in ("42", "-1", "1.5", '"text"', "bad-name", "a|b", "a;b", "0xGG"):
            with self.subTest(value=value):
                self.assert_failure(self.invoke(f"@block config:\nx {value}\n@blockend"))

    def test_invalid_utf8_is_rejected(self):
        self.assert_failure(self.invoke(b"@block config:\nx \xff\n@blockend"))

    def test_rif_does_not_execute_flatlang_source(self):
        for source in ("#TEST", "@TABLE config\n| dato | valor |\n@END",
                       "@block config:\n#TEST dummy\n@blockend",
                       "@block config:\n#RIF hello\n@blockend"):
            with self.subTest(source=source):
                self.assert_failure(self.invoke(source))
                self.assertFalse((self.root / "test.bin").exists())

    def test_flatlang_does_not_accept_rif_blocks(self):
        self.input.write_text("@block config:\nx 0xA5\n@blockend", encoding="utf-8")
        output = self.root / "forbidden.fmem"
        process = self.run_command(FLATLANG, "--build-mem", self.input, "-o", output)
        self.assertEqual(process.returncode, 1)
        self.assertFalse(output.exists())

    def test_large_table_and_lookup(self):
        rows = [f"key{i} 0x{i % 256:02X}" for i in range(10000)]
        self.assert_success(self.invoke("@block large:\n" + "\n".join(rows) + "\n@blockend"))
        self.assert_same_package("@TABLE large\n| dato | valor |\n" +
                                 "".join(f"| {row.replace(' ', ' | ')} |\n" for row in rows) +
                                 "@END\n")
        binary, _ = self.compile_generated(
            "RULE Emit:\nIFSLOT $large.dato\nPUT ?valor\nENDIFSLOT", "Emit key9999")
        self.assertEqual(binary, bytes([9999 % 256]))

    def test_long_lines_are_not_truncated(self):
        value = "0" * 70000 + "1"
        self.assert_success(self.invoke(f"@block wide:\nx {value}\n@blockend"))
        self.assert_same_package(f"@TABLE wide\n| dato | valor |\n| x | {value} |\n@END")

    def test_repeated_execution_replaces_previous_tables(self):
        self.assert_success(self.invoke("@block old:\nx 0xA5\n@blockend"))
        self.assert_success(self.invoke("@block new:\ny 0x5A\n@blockend"))
        self.assert_same_package("@TABLE new\n| dato | valor |\n| y | 0x5A |\n@END")
        self.assertEqual((self.build / "code.flang").read_bytes(), b"")

    def test_failed_package_does_not_activate_an_old_package(self):
        self.assert_success(self.invoke("@block config:\nx 0xA5\n@blockend"))
        previous = self.package.read_bytes()
        process = self.invoke("@block config:\nx 42\n@blockend")
        self.assertEqual(process.returncode, 1)
        self.assertEqual(self.package.read_bytes(), previous)
        self.assertEqual((self.build / "orchestator.flang").read_bytes(), b"")

    def test_missing_file_and_wrong_argument_count(self):
        for arguments in ([], [self.root / "missing.rif"], ["one.rif", "two.rif"]):
            with self.subTest(arguments=arguments):
                self.assert_failure(self.run_command(RIF, *arguments))
                self.assertFalse(self.build.exists())

    def test_output_directory_collision_is_reported(self):
        self.build.write_text("not a directory", encoding="utf-8")
        self.assert_failure(self.invoke("@block config:\n@blockend"))

    def test_generated_files_cannot_overwrite_input(self):
        self.build.mkdir()
        source = "@block config:\nx 0xA5\n@blockend"
        for name in ("orchestator.flang", "data.flang", "core.flang", "code.flang",
                     "linker", "tablas.flang", "bloques.fmem"):
            path = self.build / name
            path.write_text(source, encoding="utf-8")
            with self.subTest(name=name):
                process = self.run_command(RIF, path)
                self.assertEqual(process.returncode, 1)
                self.assertIn("entrada debe ser distinta", process.stderr)
                self.assertEqual(path.read_text(encoding="utf-8"), source)
            path.unlink()

    def test_input_hard_link_is_also_protected(self):
        self.build.mkdir()
        source = "@block config:\nx 0xA5\n@blockend"
        self.input.write_text(source, encoding="utf-8")
        linked = self.build / "data.flang"
        try:
            os.link(self.input, linked)
        except OSError as error:
            self.skipTest(f"Hard links unavailable: {error}")
        process = self.run_command(RIF, self.input)
        self.assertEqual(process.returncode, 1)
        self.assertEqual(self.input.read_text(encoding="utf-8"), source)
        self.assertEqual(linked.read_text(encoding="utf-8"), source)

    def test_unwritable_package_is_reported(self):
        self.build.mkdir()
        self.package.mkdir()
        process = self.invoke("@block config:\n@blockend")
        self.assertEqual(process.returncode, 1)
        self.assertTrue(process.stderr)
        self.assertEqual((self.build / "orchestator.flang").read_bytes(), b"")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rif", type=Path, required=True)
    parser.add_argument("--flatlang", type=Path, required=True)
    arguments = parser.parse_args()
    RIF, FLATLANG = arguments.rif.resolve(), arguments.flatlang.resolve()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
