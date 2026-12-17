import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core import FlatLangError, LINK_ORDER, compile_sources
from core.table_backends import InMemoryTableStore, SQLiteMemoryTableStore
from main import link_project


def compile_program(*, data="", core="", orch="", code=""):
    return compile_sources(data.splitlines(), core.splitlines(), orch.splitlines(), code.splitlines())


class LinkerTests(unittest.TestCase):
    def test_linker_order_is_data_core_orch_code(self) -> None:
        self.assertEqual(LINK_ORDER, ("DATA", "CORE", "ORCH", "CODE"))

    def test_linker_reads_the_four_named_files_and_resolves_data_before_code(self) -> None:
        contents = {
            "data.flang": "BUFFER ZERO8 = 244\nPUSH BUFFER\n",
            "core.flang": "DEFINE ZERO8 0x00\nEMISOR BYTE ZERO8\n",
            "orquestador.flang": "RULE CopyData:\n    BYTE BUFFER\n",
            "code.flang": "CopyData\n",
        }
        with TemporaryDirectory() as directory_name:
            directory = Path(directory_name)
            for name, content in contents.items():
                (directory / name).write_text(content, encoding="utf-8")
            linker_path = directory / "linker"
            linker_path.write_text(
                "DATA ./data.flang\n"
                "CORE ./core.flang\n"
                "ORCH ./orquestador.flang\n"
                "CODE ./code.flang\n",
                encoding="utf-8",
            )
            compilation, input_paths = link_project(linker_path)
        self.assertEqual(bytes(compilation.binary().data), b"\xF4\xF4")
        self.assertEqual(len(input_paths), 5)

    def test_linker_rejects_wrong_file_order(self) -> None:
        with TemporaryDirectory() as directory_name:
            linker_path = Path(directory_name) / "linker"
            linker_path.write_text(
                "CORE ./core.flang\nDATA ./data.flang\nORCH ./orch.flang\nCODE ./code.flang\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(FlatLangError, "se esperaba DATA ruta"):
                link_project(linker_path)

    def test_core_definitions_resolve_in_data_and_orchestrator_rules(self) -> None:
        result = compile_program(
            data="BUFFER ZERO8 = 244",
            core="DEFINE ZERO8 0x00\nEMISOR BYTE ZERO8",
            orch="RULE CopyData:\n    BYTE BUFFER",
            code="CopyData",
        )
        self.assertEqual(result.data.entries[0].width_bits, 8)
        self.assertEqual(result.code.bit_length, 8)
        self.assertEqual(bytes(result.code.data), b"\xF4")

    def test_data_bits_are_published_before_code_rules(self) -> None:
        result = compile_program(
            data=(
                'A 11111111 = 1\n'
                'B 000000 = b"101010"\n'
                "SKIP 00000000 = 2\n"
                "PUSH B\nPUSH A"
            ),
            core="EMISOR BIT 0",
            orch="RULE One:\n    BIT 1",
            code="One",
        )
        self.assertEqual([push.name for push in result.data.pushes], ["B", "A"])
        self.assertEqual([push.bit_offset for push in result.data.pushes], [0, 6])
        self.assertEqual(result.binary().bit_length, 15)
        self.assertEqual(bytes(result.binary().data), b"\xA8\x06")

    def test_code_accepts_rule_names_and_expands_rule_instructions(self) -> None:
        result = compile_program(
            core=(
                "DEFINE TAG 00101\n"
                "DEFINE HEX 0xAF\n"
                "EMISOR E5 00101\n"
                "EMISOR E8 0x00\n"
                "EMISOR E1 0"
            ),
            orch="RULE EmitValues:\n    E5 TAG\n    E8 HEX\n    E1 1",
            code="EmitValues",
        )
        self.assertEqual(result.code.bit_length, 14)
        self.assertEqual(bytes(result.code.data), bytes.fromhex("2D 7C"))

    def test_code_rejects_direct_emitter_instructions(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "instrucción y sus slots"):
            compile_program(core="EMISOR BYTE 0x00", code="BYTE 0x01")

    def test_code_rejects_unknown_rule(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "regla no definida: Missing"):
            compile_program(code="Missing")

    def test_data_reservation_keeps_exact_width_and_numeric_bytes(self) -> None:
        result = compile_program(
            data=(
                "A ZERO8 = 244\n"
                "B ONES8 = 244\n"
                'C 01010101 = b"11110000"\n'
                'D 000000 = b"000001"'
            ),
            core="DEFINE ZERO8 0x00\nDEFINE ONES8 0xFF",
        )
        self.assertEqual([entry.width_bits for entry in result.data.entries], [8, 8, 8, 6])
        self.assertEqual([bytes(entry.initial_bits.data) for entry in result.data.entries], [
            b"\xF4", b"\xF4", b"\xF0", b"\x04"
        ])
        self.assertEqual(result.data.entries[3].initial_bits.bit_length, 6)

    def test_number_requires_at_least_one_byte(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "ocupa 8 bits; no cabe en 6 bits"):
            compile_program(data="A 000000 = 1")

    def test_binary_initializer_must_match_reserved_width(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "se reservaron 8"):
            compile_program(data='A 11111111 = b"1111"')

    def test_numeric_storage_widths_are_8_16_32_bits(self) -> None:
        result = compile_program(
            data="A W8 = 255\nB W16 = 256\nC W32 = 65536",
            core="DEFINE W8 0x00\nDEFINE W16 0x0000\nDEFINE W32 0x00000000",
        )
        self.assertEqual([entry.value_bits for entry in result.data.entries], [8, 16, 32])
        self.assertEqual(
            [bytes(entry.initial_bits.data) for entry in result.data.entries],
            [b"\xFF", b"\x01\x00", b"\x00\x01\x00\x00"],
        )

    def test_strings_use_latin1_and_pad_to_reservation(self) -> None:
        result = compile_program(
            data='TEXT W32 = "Niño"\nPUNC W32 = "A; B"\nSHORT W32 = "A"',
            core="DEFINE W32 0x00000000",
        )
        self.assertEqual(bytes(result.data.entries[0].initial_bits.data), b"Ni\xF1o")
        self.assertEqual(bytes(result.data.entries[1].initial_bits.data), b"A; B")
        self.assertEqual(bytes(result.data.entries[2].initial_bits.data), b"A\x00\x00\x00")

    def test_strings_reject_characters_outside_latin1(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "fuera de Latin-1"):
            compile_program(data='TEXT 00000000 = "€"')

    def test_nll_is_zero_bits_inside_a_rule(self) -> None:
        result = compile_program(
            core="DEFINE NULL NLL\nEMISOR EMPTY NULL",
            orch="RULE Empty:\n    EMPTY NULL",
            code="Empty",
        )
        self.assertEqual(result.code.bit_length, 0)
        self.assertEqual(bytes(result.binary().data), b"")

    def test_rule_rejects_emitter_operand_with_wrong_width(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "BYTE espera 8 bits; recibió 1"):
            compile_program(
                core="EMISOR BYTE 0x00",
                orch="RULE Bad:\n    BYTE 1",
                code="Bad",
            )

    def test_rule_name_must_be_unique(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "regla repetida: Same"):
            compile_program(
                core="EMISOR BIT 0",
                orch="RULE Same:\n    BIT 0\nRULE Same:\n    BIT 1",
            )

    def test_declared_point_slot_emits_after_its_rule(self) -> None:
        result = compile_program(
            core="EMISOR BYTE 0x00",
            orch=(
                "POINT Nuevo:\n    BYTE 0x02\n"
                "POINT Other:\n    BYTE 0x03\n"
                "RULE Algo:\n    BYTE 0x01\n    SLOT Nuevo, Other"
            ),
            code="Algo Other",
        )
        self.assertEqual(result.code.bit_length, 16)
        self.assertEqual(bytes(result.code.data), b"\x01\x03")

    def test_repeated_slot_alternative_is_still_one_position(self) -> None:
        result = compile_program(
            core="EMISOR BYTE 0x00",
            orch=(
                "POINT Nuevo:\n    BYTE 0x02\n"
                "RULE Algo:\n    BYTE 0x01\n    SLOT Nuevo, Nuevo"
            ),
            code="Algo Nuevo",
        )
        self.assertEqual(result.code.bit_length, 16)
        self.assertEqual(bytes(result.code.data), b"\x01\x02")

    def test_point_cannot_be_called_without_a_rule(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "regla no definida: Nuevo"):
            compile_program(
                core="EMISOR BYTE 0x00",
                orch="POINT Nuevo:\n    BYTE 0x02\nRULE Algo:\n    BYTE 0x01",
                code="Nuevo",
            )

    def test_rule_rejects_point_that_does_not_match_its_slot(self) -> None:
        with self.assertRaisesRegex(
            FlatLangError, "slot 1 de Algo esperaba uno de \\[Nuevo, Other\\], recibió Missing"
        ):
            compile_program(
                core="EMISOR BYTE 0x00",
                orch=(
                    "POINT Nuevo:\n    BYTE 0x02\n"
                    "POINT Other:\n    BYTE 0x03\n"
                    "RULE Algo:\n    BYTE 0x01\n    SLOT Nuevo, Other"
                ),
                code="Algo Missing",
            )

    def test_point_name_must_be_unique(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "punto repetido: Same"):
            compile_program(
                core="EMISOR BIT 0",
                orch=(
                    "POINT Same:\n    BIT 0\n"
                    "POINT Same:\n    BIT 1\n"
                    "RULE Algo:\n    BIT 0"
                ),
            )


class TableTests(unittest.TestCase):
    def test_parses_semantic_row_and_data_rows_in_order(self) -> None:
        result = compile_program(
            orch=(
                "@TABLE MiTabla\n"
                "| nombre | dato | permiso | ; fila semántica\n"
                "| var1 | 0010 | 0 | ; fila de datos\n"
                "| var2 | 00000000 | 1 |\n"
                "@END"
            )
        )
        table = result.tables.find("MiTabla")
        self.assertIsNotNone(table)
        assert table is not None
        self.assertEqual(table.columns, ("nombre", "dato", "permiso"))
        self.assertEqual(table.rows, [("var1", "0010", "0"), ("var2", "00000000", "1")])
        self.assertEqual(bytes(result.binary().data), b"")

    def test_empty_table_is_valid(self) -> None:
        result = compile_program(orch="@TABLE Empty\n| key |\n@END")
        table = result.tables.find("Empty")
        self.assertIsNotNone(table)
        assert table is not None
        self.assertEqual(table.rows, [])

    def test_rejects_duplicate_table_names(self) -> None:
        source = "@TABLE Same\n| key |\n@END\n@TABLE Same\n| key |\n@END"
        with self.assertRaisesRegex(FlatLangError, "tabla repetida"):
            compile_program(orch=source)

    def test_rejects_duplicate_columns_and_ragged_rows(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "nombres de columna repetidos"):
            compile_program(orch="@TABLE T\n| key | key |\n@END")
        with self.assertRaisesRegex(FlatLangError, "se esperaban 2"):
            compile_program(orch="@TABLE T\n| key | bits |\n| only_one_cell |\n@END")

    def test_rejects_values_other_than_bits_or_words(self) -> None:
        for value in ("0xGG", "244", '"text"', "1.5", "abc-def"):
            with self.subTest(value=value):
                source = f"@TABLE T\n| dato |\n| {value} |\n@END"
                with self.assertRaisesRegex(FlatLangError, "datos deben ser bits"):
                    compile_program(orch=source)

    def test_rejects_missing_table_end(self) -> None:
        with self.assertRaisesRegex(FlatLangError, "falta @END"):
            compile_program(orch="@TABLE T\n| key |")

    def test_catalog_query_returns_matching_rows_in_source_order(self) -> None:
        result = compile_program(
            orch=(
                "@TABLE T\n| key | value |\n"
                "| var1 | 0 |\n| var2 | 1 |\n| var1 | 1 |\n@END"
            )
        )
        self.assertEqual(
            result.tables.select_equals("T", "key", "var1"),
            [("var1", "0"), ("var1", "1")],
        )

    def test_native_and_sqlite_backends_return_same_query_rows(self) -> None:
        result = compile_program(
            orch=(
                "@TABLE T\n| key | value |\n"
                "| var1 | 0 |\n| var2 | 1 |\n| var1 | 1 |\n@END"
            )
        )
        stores = (InMemoryTableStore(), SQLiteMemoryTableStore())
        try:
            for store in stores:
                store.load(result.tables.tables)
            expected = stores[0].select_equals("T", "key", "var1")
            actual = stores[1].select_equals("T", "key", "var1")
            self.assertEqual(actual, expected)
            self.assertEqual(stores[1].select_equals("T", "value", "0"), [("var1", "0")])
        finally:
            for store in stores:
                store.close()


if __name__ == "__main__":
    unittest.main()
