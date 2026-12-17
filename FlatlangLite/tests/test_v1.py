"""Contrato observable de V1 para comparar implementaciones de FlatLang."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core import FlatLangError, compile_sources
from main import link_project, read_linker
from tests.support import FIXTURE, INPUT_NAMES, copy_project, expected_project, pack_bits


def compile_project(*, data=None, core=None, orch=None, code=None):
    sources = (
        data if data is not None else (FIXTURE / "data.flang").read_text(encoding="utf-8"),
        core if core is not None else (FIXTURE / "core.flang").read_text(encoding="utf-8"),
        orch if orch is not None else (FIXTURE / "orquestador.flang").read_text(encoding="utf-8"),
        code if code is not None else (FIXTURE / "code.flang").read_text(encoding="utf-8"),
    )
    return compile_sources(*(source.splitlines() for source in sources))


class V1ProjectTests(unittest.TestCase):
    def test_linked_project_matches_independent_golden_binary(self):
        result, paths = link_project(FIXTURE / "linker")
        expected = expected_project()
        self.assertEqual(result.pushed.bit_length, expected["data_bits"])
        self.assertEqual(bytes(result.pushed.data), bytes.fromhex(expected["data_hex"]))
        self.assertEqual(result.code.bit_length, expected["code_bits"])
        self.assertEqual(bytes(result.code.data), bytes.fromhex(expected["code_hex"]))
        self.assertEqual(result.binary().bit_length, expected["binary_bits"])
        self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected["binary_hex"]))
        self.assertEqual(len(paths), 5)

    def test_adjacent_instructions_do_not_add_intermediate_byte_padding(self):
        code = (FIXTURE / "code.flang").read_text(encoding="utf-8")
        result = compile_project(code=code + "\n" + code)
        expected = expected_project()
        bits = expected["code_bitstring"] * 2
        self.assertEqual(result.code.bit_length, 130)
        self.assertEqual(bytes(result.code.data), pack_bits(bits))
        self.assertEqual(result.binary().bit_length, 154)
        self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected["data_hex"]) + pack_bits(bits))

    def test_recompilation_and_binary_export_do_not_share_mutable_buffers(self):
        first = compile_project()
        second = compile_project()
        expected = bytes.fromhex(expected_project()["binary_hex"])
        exported = first.binary()
        exported.data[0] ^= 0xFF
        self.assertEqual(bytes(first.binary().data), expected)
        first.code.data[0] ^= 0xFF
        first.pushed.data[0] ^= 0xFF
        self.assertEqual(bytes(second.binary().data), expected)
        self.assertEqual(bytes(compile_project().binary().data), expected)

    def test_failed_compilation_does_not_leak_into_the_next_project(self):
        with self.assertRaises(FlatLangError):
            compile_project(code="Emit RAX")
        result = compile_project()
        self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected_project()["binary_hex"]))

    def test_reservations_without_push_do_not_appear_in_output(self):
        data = (FIXTURE / "data.flang").read_text(encoding="utf-8")
        data = "\n".join(line for line in data.splitlines() if not line.startswith("PUSH "))
        result = compile_project(data=data)
        self.assertEqual(len(result.data.entries), 3)
        self.assertEqual(result.pushed.bit_length, 0)
        self.assertEqual(result.binary().bit_length, 65)
        self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected_project()["code_hex"]))

    def test_source_iterators_are_supported(self):
        sources = (
            iter((FIXTURE / filename).read_text(encoding="utf-8").splitlines())
            for filename in ("data.flang", "core.flang", "orquestador.flang", "code.flang")
        )
        result = compile_sources(*sources)
        self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected_project()["binary_hex"]))

    def test_project_paths_are_relative_to_linker_even_with_spaces_in_parent(self):
        with TemporaryDirectory(prefix="FlatLang V1 ") as directory:
            linker = copy_project(Path(directory) / "project with spaces")
            result, paths = link_project(linker)
            self.assertEqual(bytes(result.binary().data), bytes.fromhex(expected_project()["binary_hex"]))
            self.assertEqual(paths, [(linker.parent / name).resolve() for name in INPUT_NAMES])

    def test_missing_repeated_and_extra_linker_roles_are_rejected(self):
        manifests = (
            "",
            "DATA data.flang\nCORE core.flang\nORCH orquestador.flang\n",
            "DATA data.flang\nDATA core.flang\nORCH orquestador.flang\nCODE code.flang\n",
            "DATA data.flang\nCORE core.flang\nORCH orquestador.flang\nCODE code.flang\nCODE other.flang\n",
            "DATA data.flang\nCORE ./data.flang\nORCH orquestador.flang\nCODE code.flang\n",
            "DATA ./linker\nCORE core.flang\nORCH orquestador.flang\nCODE code.flang\n",
        )
        with TemporaryDirectory() as directory:
            linker = Path(directory) / "linker"
            for manifest in manifests:
                with self.subTest(manifest=manifest):
                    linker.write_text(manifest, encoding="utf-8")
                    with self.assertRaises(FlatLangError):
                        read_linker(linker)


class V1SourceTests(unittest.TestCase):
    def test_comments_quotes_backslashes_and_latin1_are_preserved(self):
        result = compile_project(
            data='TEXT W64 = "A;\\"\\\\Ñ" ; comentario exterior\nPUSH TEXT',
            core="DEFINE W64 0x0000000000000000",
            orch="",
            code="",
        )
        self.assertEqual(result.binary().bit_length, 64)
        self.assertEqual(bytes(result.binary().data), b'A;"\\\xD1\x00\x00\x00')

    def test_empty_and_high_latin1_strings_are_bytes(self):
        for text, expected in (("", b"\x00\x00"), ("ÿ", b"\xFF\x00"), ("\x00ÿ", b"\x00\xFF")):
            with self.subTest(text=text):
                result = compile_project(data=f'TEXT W16 = "{text}"\nPUSH TEXT', orch="", code="")
                self.assertEqual(bytes(result.binary().data), expected)

    def test_invalid_strings_are_rejected(self):
        for value in ('"A', '"A" trailing', '"\\n"', '"€"', '"AB"'):
            with self.subTest(value=value):
                with self.assertRaisesRegex(FlatLangError, "DATA.flang"):
                    compile_project(data=f"TEXT W8 = {value}", orch="", code="")

    def test_duplicate_core_definitions_emitters_and_data_names_are_rejected(self):
        cases = (
            ("DEFINE SAME 0\nDEFINE SAME 1", "", "definición repetida"),
            ("EMISOR SAME 0\nEMISOR SAME 1", "", "emisor repetido"),
            ("DEFINE W8 0x00", "SAME W8 = 0\nSAME W8 = 1", "reserva repetida"),
        )
        for core, data, error in cases:
            with self.subTest(error=error):
                with self.assertRaisesRegex(FlatLangError, error):
                    compile_project(core=core, data=data, orch="", code="")

    def test_core_definitions_take_precedence_over_data_in_static_operands(self):
        result = compile_project(
            data="VALUE W8 = 170",
            core="DEFINE W8 0x00\nDEFINE VALUE 0x55\nEMISOR BYTE W8",
            orch="RULE Emit:\nBYTE VALUE\nBYTE 0x00\nREPLACE W8 8 VALUE",
            code="Emit",
        )
        self.assertEqual(bytes(result.code.data), bytes.fromhex("55 55"))

    def test_missing_push_and_invalid_reservation_values_are_rejected(self):
        for data in ("PUSH Missing", "VALUE W8 = -1", "VALUE W8 = 1.5", "VALUE W8 = 0x12"):
            with self.subTest(data=data):
                with self.assertRaisesRegex(FlatLangError, "DATA.flang"):
                    compile_project(data=data, orch="", code="")

    def test_keyword_and_identifier_case_is_significant(self):
        with self.assertRaises(FlatLangError):
            compile_project(core="define X 1", data="", orch="", code="")
        with self.assertRaisesRegex(FlatLangError, "tabla no definida"):
            compile_project(
                data="", orch="@TABLE T\n| name |\n| RAX |\n@END\nRULE Emit:\nIFSLOT $t.name\nENDIFSLOT",
                code="",
            )
        with self.assertRaisesRegex(FlatLangError, "regla no definida"):
            compile_project(data="", orch="RULE Emit:\nBYTE 0x00", code="emit")
