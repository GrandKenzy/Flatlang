"""Replays FlatlangLite tests against C and compares compilation boundaries."""

import argparse
import ctypes
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest


ROOT = Path(__file__).resolve().parents[2]
LITE = ROOT / "FlatlangLite"
sys.path.insert(0, str(LITE))


class Source(ctypes.Structure):
    _fields_ = [("text", ctypes.c_char_p), ("length", ctypes.c_size_t)]


class Result(ctypes.Structure):
    _fields_ = [
        ("bytes", ctypes.POINTER(ctypes.c_uint8)),
        ("byte_count", ctypes.c_size_t), ("bit_count", ctypes.c_size_t),
        ("data_bits", ctypes.c_size_t), ("code_bits", ctypes.c_size_t),
        ("status", ctypes.c_int), ("error", ctypes.c_char_p),
        ("orch_line", ctypes.c_size_t), ("code_line", ctypes.c_size_t),
        ("inputs", ctypes.c_char_p * 5), ("owner", ctypes.c_void_p),
    ]


class NativeCompiler:
    def __init__(self, library):
        self.library = ctypes.CDLL(str(library))
        self.library.fl_compile_sources.argtypes = [ctypes.POINTER(Source), ctypes.POINTER(Result)]
        self.library.fl_compile_sources.restype = ctypes.c_int
        self.library.fl_compile_sources_at.argtypes = [
            ctypes.POINTER(Source), ctypes.c_char_p, ctypes.POINTER(Result),
        ]
        self.library.fl_compile_sources_at.restype = ctypes.c_int
        self.library.fl_build_memory.argtypes = [
            ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t, ctypes.POINTER(Result),
        ]
        self.library.fl_build_memory.restype = ctypes.c_int
        self.library.fl_compile_project.argtypes = [ctypes.c_char_p, ctypes.POINTER(Result)]
        self.library.fl_compile_project.restype = ctypes.c_int
        self.library.fl_result_free.argtypes = [ctypes.POINTER(Result)]
        self.library.fl_result_free.restype = None

    def compile(self, texts, base_dir=None):
        encoded = [text.encode("utf-8") for text in texts]
        sources = (Source * 4)(*(Source(text, len(text)) for text in encoded))
        result = Result()
        try:
            origin = str(base_dir).encode("utf-8") if base_dir is not None else None
            self.library.fl_compile_sources_at(sources, origin, ctypes.byref(result))
            return (
                result.status,
                ctypes.string_at(result.bytes, result.byte_count) if result.byte_count else b"",
                result.bit_count, result.data_bits, result.code_bits,
                result.error.decode("utf-8") if result.error else "",
                result.orch_line, result.code_line,
            )
        finally:
            self.library.fl_result_free(ctypes.byref(result))
            # The release operation is deliberately idempotent.
            self.library.fl_result_free(ctypes.byref(result))

    def build_memory(self, paths):
        encoded = [str(path).encode("utf-8") for path in paths]
        sources = (ctypes.c_char_p * len(encoded))(*encoded)
        result = Result()
        try:
            self.library.fl_build_memory(sources, len(encoded), ctypes.byref(result))
            return (result.status,
                    ctypes.string_at(result.bytes, result.byte_count) if result.byte_count else b"",
                    result.error.decode("utf-8") if result.error else "")
        finally:
            self.library.fl_result_free(ctypes.byref(result))

    def project(self, path):
        result = Result()
        try:
            self.library.fl_compile_project(str(path).encode("utf-8"), ctypes.byref(result))
            return (
                result.status,
                ctypes.string_at(result.bytes, result.byte_count) if result.byte_count else b"",
                result.bit_count, result.data_bits, result.code_bits,
                result.error.decode("utf-8") if result.error else "",
            )
        finally:
            self.library.fl_result_free(ctypes.byref(result))


def generated_cases(compare):
    rng = random.Random(0xF1A7C)
    core = "\n".join(
        ["DEFINE EMPTY NLL", "EMISOR E0 NLL"]
        + [f"EMISOR E{width} " + "0" * width for width in range(1, 34)]
    )
    for _ in range(220):
        body = []
        bits = 0
        for _ in range(18):
            if bits and rng.randrange(3) == 0:
                width = rng.randrange(1, min(33, bits) + 1)
                offset = rng.randrange(bits - width + 1)
                value = "".join(rng.choice("01") for _ in range(width))
                body.append(f"REPLACE {'0' * width} {offset} {value}")
            else:
                width = rng.randrange(34)
                value = "".join(rng.choice("01") for _ in range(width)) if width else "EMPTY"
                body.append(f"E{width} {value}")
                bits += width
        compare([], core.splitlines(), ("RULE Emit:\n" + "\n".join(body)).splitlines(),
                ["Emit"] * rng.randrange(1, 4))

    widths = (8, 16, 32, 64, 128, 256, 512, 1024)
    core = "\n".join(f"DEFINE W{width} 0x" + "00" * (width // 8) for width in widths)
    body = []
    for index, width in enumerate(widths):
        body.extend([f"{'IFSLOT' if not index else 'ELIFSLOT'} IMM W{width}",
                     "PUT ?value LE", "PUT ?value BE"])
    body.append("ENDIFSLOT")
    orch = ("RULE Number:\n" + "\n".join(body)).splitlines()
    values = [0, 1]
    for boundary in widths[:-1]:
        values.extend([(1 << boundary) - 1, 1 << boundary])
    values.extend(rng.getrandbits(rng.randrange(513)) for _ in range(120))
    for value in values:
        for token in (str(value), hex(value), bin(value)):
            compare([], core.splitlines(), orch, ["Number " + token])

    # Latin-1 payloads are encoded as UTF-8 in the source and as bytes in DATA.
    for codepoint in range(256):
        if chr(codepoint).isspace() or codepoint in (ord('"'), ord("\\")):
            continue
        compare([f'TEXT 00000000 = "{chr(codepoint)}"', "PUSH TEXT"], [], [], [])

    # Grow both the table catalog and row indexes beyond their initial capacities.
    tables = []
    code = []
    for table in range(20):
        tables.extend([f"@TABLE T{table}", "| name | bits |"])
        tables.extend(f"| R{row} | 0x{(row + table) % 256:02x} |" for row in range(120))
        tables.extend(["| R0 | 0xFF |", "@END", f"RULE Read{table}:",
                       f"IFSLOT $T{table}.name", "PUT ?bits", "ENDIFSLOT"])
        code.extend([f"Read{table} R0", f"Read{table} R119", f"Read{table} R0"])
    compare([], [], tables, code)

    # Truncated grammar and malformed input must fail in both implementations.
    for statement in (
        "SLOT", "SLOT ,", "IFSLOT", "IFSLOT IMM", "ELSESLOT", "ENDIFSLOT",
        "JUMP", "JUMP Missing", "JUMPIF IMM 0000", "JUMPEND",
        "REPLACE 1 -1 0", "REPLACE 1 18446744073709551616 0",
        'FERROR "bad\\q"', 'FERROR "unterminated', "PUT ?value",
    ):
        compare([], [], ("RULE Invalid:\n" + statement).splitlines(), [])

    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [
            pool.submit(compare, [], ["EMISOR B 00000000"],
                        ["RULE Value:", f"B 0x{value:02x}"], ["Value"])
            for value in range(128)
        ]
        for job in jobs:
            job.result()


def project_cases(native):
    import main as lite_main
    from core.errors import FlatLangError
    from tests import support

    count = 0
    with TemporaryDirectory(prefix="FlatLang C Ñ ") as directory:
        linker = support.copy_project(Path(directory) / "日本語 project")
        for crlf in (False, True):
            if crlf:
                for name in support.INPUT_NAMES:
                    path = linker.parent / name
                    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
            expected, _ = lite_main.link_project(linker)
            actual = native.project(linker)
            wanted = (bytes(expected.binary().data), expected.binary().bit_length,
                      expected.pushed.bit_length, expected.code.bit_length)
            if actual[0] or actual[1:5] != wanted:
                raise AssertionError(f"Unicode/CRLF project mismatch: {actual}")
            count += 1
        for manifest in (
            "", "DATA data.flang\n", "CORE core.flang\n",
            "DATA data.flang\nCORE data.flang\nORCH orquestador.flang\nCODE code.flang\n",
            "DATA data.flang\nCORE core.flang\nORCH orquestador.flang\nCODE code.flang\nCODE code.flang\n",
        ):
            linker.write_text(manifest, encoding="utf-8")
            try:
                lite_main.link_project(linker)
            except FlatLangError:
                pass
            else:
                raise AssertionError("Malformed manifest unexpectedly accepted by Lite")
            actual = native.project(linker)
            if actual[0] != 1:
                raise AssertionError(f"Malformed manifest accepted by C: {actual}")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    native = NativeCompiler(args.library.resolve())
    executable = args.executable.resolve()
    import core
    import core.compiler
    from core.errors import FlatLangError, ForcedError
    import main as lite_main
    from tests import support

    original = core.compile_sources
    count = 0
    lock = threading.Lock()

    def compare(data_lines, core_lines, orch_lines, code_lines, **kwargs):
        nonlocal count
        snapshots = [list(lines) for lines in (data_lines, core_lines, orch_lines, code_lines)]
        texts = ["\n".join(line.rstrip("\r\n") for line in lines) for lines in snapshots]
        expected_error = None
        expected = None
        try:
            expected = original(*snapshots, **kwargs)
        except FlatLangError as exc:
            expected_error = exc
        actual = native.compile(texts, kwargs.get("base_dir"))
        with lock:
            count += 1
        if expected_error is not None:
            status = 2 if isinstance(expected_error, ForcedError) else 1
            if actual[0] != status:
                raise AssertionError(
                    f"C status {actual[0]} != Lite {status}: {actual[5]}\n"
                    f"Lite: {expected_error}\n" + "\n".join(text[:800] for text in texts)
                )
            if status == 2:
                if (expected_error.message not in actual[5] or
                        actual[6:] != (expected_error.orch_line, expected_error.code_line)):
                    raise AssertionError(f"FERROR differs: C {actual[5]}, Lite {expected_error}")
            raise expected_error
        if actual[0]:
            raise AssertionError(f"C rejected a valid Lite program: {actual[5]}\n{texts}")
        wanted = (bytes(expected.binary().data), expected.binary().bit_length,
                  expected.pushed.bit_length, expected.code.bit_length)
        if actual[1:5] != wanted:
            raise AssertionError(f"Binary mismatch: C {actual[1:5]!r}, Lite {wanted!r}\n{texts}")
        return expected

    def run_native_cli(linker, *arguments, cwd):
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [str(executable), str(linker), *(str(argument) for argument in arguments)],
            cwd=cwd, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=15,
        )

    core.compile_sources = compare
    core.compiler.compile_sources = compare
    lite_main.compile_sources = compare
    support.run_project_cli = run_native_cli
    suite = unittest.defaultTestLoader.discover(str(LITE), top_level_dir=str(LITE))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        return 1
    # Invalid generated inputs are checked by compare and then re-raised as Lite errors.
    def generated_compare(*sources):
        try:
            return compare(*sources)
        except FlatLangError:
            return None
    generated_cases(generated_compare)
    projects = project_cases(native)
    print(f"Parity OK: {result.testsRun} Lite tests, {count} C/Lite source comparisons, "
          f"{projects} project comparisons; native CLI tested.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
