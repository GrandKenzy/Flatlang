"""Cross-language FMEM bytes, mixed packages, CLI and damaged-file tests."""

import argparse
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

from parity import NativeCompiler

ROOT = Path(__file__).resolve().parents[2]
LITE = ROOT / "FlatlangLite"
sys.path.insert(0, str(LITE))

from core import compile_sources
from core.errors import FlatLangError
from core.fmem_format import HEADER, INDEX, MISSING, STRING, TABLE, U64
from core.fmem_reader import decode_memory
from core.fmem_writer import build_memory
from tests.fmem_fixture import CODE, CORE, EXPECTED, EXPECTED_BITS, RULES, TABLES_A, TABLES_B, write_project


def cli(command, *args, cwd):
    return subprocess.run(
        [*command, *(str(arg) for arg in args)], cwd=cwd, capture_output=True,
        text=True, encoding="utf-8", timeout=30,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"},
    )


def corruptions(data):
    """Structural mutations target offsets, counts and prepared lookup paths."""
    for length in (0, 1, 8, 32, 63, 64, len(data) - 1):
        yield f"truncate_{length}", data[:length]
    for offset, value in ((0, 0), (8, 2), (16, len(data) + 1), (24, MISSING),
                          (32, MISSING), (40, 0), (48, 0), (56, 1)):
        changed = bytearray(data)
        U64.pack_into(changed, offset, value)
        yield f"header_{offset}", changed
    table_offset = U64.unpack_from(data, 48)[0]
    string_count = U64.unpack_from(data, 32)[0]
    name, columns, rows, co, cells, indexes = TABLE.unpack_from(data, table_offset)
    for offset, value in ((table_offset, string_count), (table_offset + 8, 0),
                          (table_offset + 16, MISSING), (table_offset + 24, MISSING),
                          (table_offset + 32, 0), (table_offset + 40, MISSING),
                          (co, string_count), (cells, string_count),
                          (indexes, MISSING), (indexes + 8, 7)):
        changed = bytearray(data)
        U64.pack_into(changed, offset, value)
        yield f"table_{offset}", changed
    for sid in range(string_count):
        record = HEADER.size + sid * STRING.size
        text, length, bits, count = STRING.unpack_from(data, record)
        if sid == 0:
            for offset, value in ((record, MISSING), (record + 8, MISSING), (record + 16, 1)):
                changed = bytearray(data)
                U64.pack_into(changed, offset, value)
                yield f"string_{offset}", changed
            changed = bytearray(data)
            changed[text] = 0xFF
            yield "string_non_ascii", changed
        if count != MISSING:
            changed = bytearray(data)
            changed[bits] ^= 0x80
            yield f"payload_{sid}", changed
            if count % 8:
                changed = bytearray(data)
                changed[bits + count // 8] |= 1
                yield f"padding_{sid}", changed
                break
    buckets, capacity = INDEX.unpack_from(data, indexes)
    occupied = [slot for slot in range(capacity)
                if U64.unpack_from(data, buckets + slot * 8)[0] != MISSING]
    changed = bytearray(data)
    U64.pack_into(changed, buckets + occupied[0] * 8, rows)
    yield "index_row_out_of_bounds", changed
    changed = bytearray(data)
    U64.pack_into(changed, buckets + occupied[0] * 8, MISSING)
    yield "index_missing_key", changed
    changed = bytearray(data)
    for slot in range(capacity):
        U64.pack_into(changed, buckets + slot * 8, 0)
    yield "index_full", changed
    changed = bytearray(data)
    for slot in occupied:
        if U64.unpack_from(changed, buckets + slot * 8)[0] == 0:
            U64.pack_into(changed, buckets + slot * 8, 1)
            break
    yield "index_wrong_duplicate", changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    native = NativeCompiler(args.library.resolve())
    commands = {"c": [str(args.executable.resolve())],
                "lite": [sys.executable, "-B", str(LITE / "main.py")]}
    checks = 0
    with TemporaryDirectory(prefix="FMEM cross Ñ ") as temporary:
        root = Path(temporary)
        a, b = root / "tablas uno.flang", root / "tablas dos.flang"
        a.write_text(TABLES_A, encoding="utf-8")
        b.write_text(TABLES_B, encoding="utf-8")
        expected_package = build_memory([a, b])
        status, package, error = native.build_memory([a, b])
        assert not status, error
        assert package == expected_package
        checks += 1
        # Exercise pool, metadata, indexes, duplicates and buffer growth.
        rng = random.Random(0xF1A7)
        for tables, rows in ((1, 0), (1, 1), (3, 17), (9, 150), (1, 10000)):
            generated = root / "generated.flang"
            with generated.open("w", encoding="utf-8") as stream:
                for table in range(tables):
                    stream.write(f"@TABLE T{table}\n| key | bits | flag |\n")
                    for row in range(rows):
                        bits = format(rng.randrange(1 << 17), "017b")
                        stream.write(f"| K{row // 2} | {bits} | 0x{row % 256:02x} |\n")
                    stream.write("@END\n")
            wanted = build_memory([generated])
            status, packed, error = native.build_memory([generated])
            assert not status, error
            assert packed == wanted, (tables, rows, len(packed), len(wanted))
            decode_memory(packed)
            (root / "generated.fmem").write_bytes(packed)
            result = native.compile(["", "", 'LMEM "generated.fmem"', ""], root)
            assert not result[0], result[5]
            checks += 1
        for engine, command in commands.items():
            output = root / f"{engine}.fmem"
            process = cli(command, "--build-mem", a, b, "-o", output, cwd=root)
            assert process.returncode == 0, process.stderr
            assert output.read_bytes() == expected_package
            checks += 1
        # Both readers load both writers' packages, with ORCH in a subdirectory.
        for writer in commands:
            for reader, command in commands.items():
                project = root / f"project-{writer}-{reader}"
                linker = write_project(project, f'LMEM "../{writer}.fmem"\n' + RULES)
                (project / f"{writer}.fmem").write_bytes((root / f"{writer}.fmem").read_bytes())
                output = project / "out.bin"
                process = cli(command, linker, "-o", output, cwd=root)
                assert process.returncode == 0, process.stderr
                assert output.read_bytes() == EXPECTED
                result = native.project(linker)
                assert result[:3] == (0, EXPECTED, EXPECTED_BITS), result
                checks += 1
        (root / "a.fmem").write_bytes(build_memory([a]))
        (root / "b.fmem").write_bytes(native.build_memory([b])[1])
        extra_rules = """RULE Jump:
JUMPIF $Registers.name
JUMP Destination
JUMPELSE
FERROR "missing"
JUMPEND
POINT Destination:
IFSLOT $Registers.name
PUT ?bits
ENDIFSLOT
"""
        prefix = 'LMEM "a.fmem"\nLMEM "b.fmem"\n'
        inline = "@TABLE Local\n| name | bits |\n| local | 0xF |\n@END\n"
        orch = prefix + inline + RULES + extra_rules
        code = CODE + "Jump RAX\n"
        wanted = compile_sources([], CORE.splitlines(), orch.splitlines(), code.splitlines(), base_dir=root)
        result = native.compile(["", CORE, orch, code], root)
        assert result[0] == 0 and result[1:3] == (bytes(wanted.binary().data), wanted.binary().bit_length), result
        checks += 1
        for label, changed in corruptions(expected_package):
            try:
                decode_memory(changed)
            except FlatLangError:
                pass
            else:
                raise AssertionError(f"Lite accepted corruption: {label}")
            (root / "broken.fmem").write_bytes(changed)
            actual = native.compile(["", "", 'LMEM "broken.fmem"', ""], root)
            assert actual[0] == 1, (label, actual)
            checks += 1
        for text in ('RULE Bad:\nFERROR "never"', 'LMEM "a.fmem"', "@TABLE T\n| key |",
                     "@TABLE T\n| key |\n| 123 |\n@END"):
            a.write_text(text, encoding="utf-8")
            try:
                build_memory([a])
            except FlatLangError:
                pass
            else:
                raise AssertionError("Lite accepted invalid table source")
            assert native.build_memory([a])[0] == 1
            checks += 1
    print(f"FMEM parity OK: {checks} cross-language checks; package bytes and final binaries identical.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
