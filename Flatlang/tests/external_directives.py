"""Build external C directives with FlatLang and exercise namespaced ORCH calls."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from native_discovery import execute


class ExternalDirectives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = TemporaryDirectory(prefix="external-directives-")
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(temporary.name)
        cls.project = cls.root / "project"
        cls.project.mkdir()
        cls.extension = cls.project / "directives with spaces"
        cls.extension.mkdir()
        cls.header = cls.extension / "rifdir.h"
        cls.header.write_text(
            "#ifndef RIF_TEST_H\n#define RIF_TEST_H\n"
            "typedef struct FlContext FlContext;\n"
            "void hello(FlContext *context);\n"
            "/* void PHANTOM(FlContext *context); */\n#endif\n", encoding="utf-8")
        (cls.extension / "hello.c").write_text(
            '#include "rifdir.h"\n#include <stdio.h>\n'
            'void hello(FlContext *c) { (void)c; puts("Hola, soy RIF"); }\n'
            'void HIDDEN(FlContext *c) { (void)c; puts("hidden"); }\n', encoding="utf-8")
        cls.import_line = 'DIRECTIVE "directives with spaces/rifdir.h" RIF ; extension\n'
        cls.manifest = "DATA data\nCORE core\nORCH orch\nCODE code\n"
        cls.linker = cls.project / "linker"
        cls.linker.write_text(cls.manifest + cls.import_line, encoding="utf-8")
        cache = {}
        for line in (ARGS.build / "CMakeCache.txt").read_text(encoding="utf-8").splitlines():
            if "=" in line and ":" in line.split("=", 1)[0] and not line.startswith(("//", "#")):
                key, value = line.split("=", 1)
                cache[key.split(":", 1)[0]] = value
        cls.build = cls.root / "build"
        options = [ARGS.cmake, "-S", ARGS.source, "-B", cls.build, "-G", cache["CMAKE_GENERATOR"],
                   "-DBUILD_TESTING=OFF", "-DFL_BUILD_BENCHMARKS=OFF",
                   f"-DFL_PROJECT_LINKER={cls.linker}"]
        for name in ("CMAKE_C_COMPILER", "CMAKE_C_COMPILER_TARGET", "CMAKE_C_FLAGS",
                     "CMAKE_EXE_LINKER_FLAGS", "CMAKE_SHARED_LINKER_FLAGS", "CMAKE_BUILD_TYPE",
                     "CMAKE_MAKE_PROGRAM", "CMAKE_TOOLCHAIN_FILE"):
            if cache.get(name):
                options.append(f"-D{name}={cache[name]}")
        execute(options)
        cls.build_command = [ARGS.cmake, "--build", cls.build, "--target", "flatlang",
                             "--parallel", "2", "--config", "Release"]
        execute(cls.build_command)
        cls.executable = next(p for p in (
            cls.build / "flatlang.exe", cls.build / "Release/flatlang.exe",
            cls.build / "flatlang", cls.build / "Release/flatlang") if p.is_file())
        cls.fingerprint = hashlib.sha256((ARGS.source / "src/directives.c").read_bytes()).digest()

    def setUp(self):
        self.sources = {"data": "", "core": "EMISOR BYTE 00000000",
                        "orch": "#RIF hello\nRULE Emit:\nBYTE 0xA5", "code": "Emit"}
        self.imports = self.import_line
        self.output = self.root / self.id().split(".")[-1]

    def invoke(self, output=None):
        for name, text in self.sources.items():
            (self.project / name).write_text(text, encoding="utf-8")
        self.linker.write_text(self.manifest + self.imports, encoding="utf-8")
        return subprocess.run([str(self.executable), str(self.linker), "-o", str(output or self.output)],
                              cwd=self.project, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=15)

    def assert_rejected(self, result, message=None):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertFalse(self.output.exists())
        self.assertNotIn("Hola, soy RIF", result.stdout)
        if message:
            self.assertIn(message, result.stderr)

    def test_hello_executes_once_without_entering_binary(self):
        self.sources["code"] = "Emit\nEmit"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("Hola, soy RIF"), 1)
        self.assertEqual(self.output.read_bytes(), b"\xa5\xa5")

    def test_empty_code_produces_empty_binary(self):
        self.sources["orch"], self.sources["code"] = "#RIF hello", ""
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Hola, soy RIF", result.stdout)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_unknown_and_unexposed_calls_are_errors(self):
        for call in ("#RIF absent", "#RIF HIDDEN", "#RIF PHANTOM", "#OTHER hello", "#hello"):
            with self.subTest(call=call):
                self.sources["orch"] = call
                self.assert_rejected(self.invoke(), "directiva desconocida")

    def test_missing_call_and_extra_arguments_are_errors(self):
        for call in ("#RIF", "#RIF hello 1", '#RIF hello "text"'):
            with self.subTest(call=call):
                self.sources["orch"] = call
                self.assert_rejected(self.invoke())

    def test_import_is_required_in_each_project(self):
        self.imports = ""
        self.assert_rejected(self.invoke(), "no declarado en el linker")

    def test_prefix_and_header_must_match_compiled_module(self):
        for line in ('DIRECTIVE "directives with spaces/rifdir.h" OTHER\n',
                     'DIRECTIVE "other.h" RIF\n'):
            with self.subTest(line=line):
                self.imports = line
                self.assert_rejected(self.invoke(), "no fue compilada con este motor")

    def test_duplicate_prefix_is_rejected(self):
        self.imports *= 2
        self.assert_rejected(self.invoke(), "prefijo de directiva repetido")

    def test_invalid_manifest_entries_are_rejected(self):
        for line in ('DIRECTIVE "directives with spaces/rifdir.h"\n',
                     'DIRECTIVE "directives with spaces/rifdir.h" 9RIF\n',
                     'DIRECTIVE "directives with spaces/rifdir.h" RIF extra\n',
                     'DIRECTIVE "unterminated\n', 'DIRECTIVE "" RIF\n',
                     'DIRECTIVE header.h RIF\n'):
            with self.subTest(line=line):
                self.imports = line
                self.assert_rejected(self.invoke())

    def test_external_calls_are_rejected_outside_orch(self):
        self.sources["orch"] = "RULE Emit:\nBYTE 0xA5"
        for role in ("data", "core", "code"):
            previous = self.sources[role]
            self.sources[role] = "#RIF hello"
            with self.subTest(role=role):
                self.assert_rejected(self.invoke())
            self.sources[role] = previous

    def test_sources_and_header_cannot_be_overwritten(self):
        for path in (self.header, self.extension / "hello.c"):
            with self.subTest(path=path):
                content = path.read_bytes()
                result = self.invoke(output=path)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(path.read_bytes(), content)

    def test_z_new_file_and_header_export_need_only_rebuild(self):
        # No core or CMake modifications, no runtime shared-library loading.
        (self.extension / "extra.c").write_text(
            '#include "rifdir.h"\n#include <stdio.h>\n'
            'void EXTRA_932(FlContext *c, size_t n, const char *s, size_t m) {\n'
            '    (void)c; printf("Discovered %zu [%s] %zu\\n", n, s, m);\n}\n', encoding="utf-8")
        self.header.write_text(self.header.read_text(encoding="utf-8").replace(
            "#endif", "#include <stddef.h>\nvoid EXTRA_932(FlContext *, size_t n,\n"
            "    const char *s, size_t);\n#endif"), encoding="utf-8")
        self.linker.write_text(self.manifest + self.import_line, encoding="utf-8")
        execute(self.build_command)
        for args in ('', '1 "two"', '1 "two" 3 4', '1 bare 3', '1 "a"3',
                     '1 "unterminated 3', '1 "bad\\z" 3', '1 "a" -1', '0x1 "x" 2'):
            self.sources["orch"] = "#RIF EXTRA_932 " + args
            result = self.invoke()
            self.assert_rejected(result)
            self.assertNotIn("Discovered", result.stdout)
        self.sources["orch"] = ('#RIF EXTRA_932 7 "a ; b \\"text\\"" 11 ; comment\n'
                                'RULE Emit:\nBYTE 0xA5')
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Discovered 7 [a ; b "text"] 11', result.stdout)
        self.assertEqual(self.output.read_bytes(), b"\xa5")
        self.assertEqual(hashlib.sha256((ARGS.source / "src/directives.c").read_bytes()).digest(),
                         self.fingerprint)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--cmake", required=True)
    ARGS = parser.parse_args()
    ARGS.source, ARGS.build = ARGS.source.resolve(), ARGS.build.resolve()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
