"""Prove that adding a .c and a header export needs no engine/build-list edits."""

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def execute(arguments, cwd=None):
    result = subprocess.run([str(value) for value in arguments], cwd=cwd, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    if result.returncode:
        raise AssertionError(f"Command failed: {arguments}\n{result.stdout}\n{result.stderr}")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--cmake", required=True)
    args = parser.parse_args()
    cache = {}
    for line in (args.build / "CMakeCache.txt").read_text(encoding="utf-8").splitlines():
        if "=" in line and ":" in line.split("=", 1)[0] and not line.startswith(("//", "#")):
            key, value = line.split("=", 1)
            cache[key.split(":", 1)[0]] = value
    with TemporaryDirectory(prefix="native-discovery-") as directory:
        root = Path(directory)
        source, build = root / "source", root / "build"
        source.mkdir()
        shutil.copyfile(args.source / "CMakeLists.txt", source / "CMakeLists.txt")
        for folder in ("src", "include", "natdirs", "cmake"):
            shutil.copytree(args.source / folder, source / folder)
        engine = source / "src/directives.c"
        fingerprint = hashlib.sha256(engine.read_bytes()).digest()
        options = [args.cmake, "-S", source, "-B", build, "-G", cache["CMAKE_GENERATOR"],
                   "-DBUILD_TESTING=OFF", "-DFL_BUILD_BENCHMARKS=OFF"]
        for name in ("CMAKE_C_COMPILER", "CMAKE_C_COMPILER_TARGET", "CMAKE_C_FLAGS",
                     "CMAKE_EXE_LINKER_FLAGS", "CMAKE_SHARED_LINKER_FLAGS", "CMAKE_BUILD_TYPE",
                     "CMAKE_MAKE_PROGRAM", "CMAKE_TOOLCHAIN_FILE"):
            if cache.get(name):
                options.append(f"-D{name}={cache[name]}")
        execute(options)
        command = [args.cmake, "--build", build, "--target", "flatlang", "--parallel", "2",
                   "--config", "Release"]
        execute(command)
        header = source / "natdirs/main.h"
        declarations = header.read_text(encoding="utf-8")
        (source / "natdirs/arbitrary_probe.c").write_text(
            '#include "main.h"\n#include "internal.h"\n'
            'void AUTO_937(FlContext *c) { if (!fl_file_touch(c, "auto.bin")) fl_fail(c, "IO"); }\n'
            'void HEADER_ONLY(FlContext *c) { if (!fl_file_touch(c, "header.bin")) fl_fail(c, "IO"); }\n',
            encoding="utf-8")
        header.write_text(declarations.replace("#endif",
            "/* void PHANTOM(FlContext *context); */\n"
            "// void GHOST(FlContext *context);\n"
            "void AUTO_937(FlContext *context);\n#endif"), encoding="utf-8")
        # A regular incremental build must discover the new .c and export.
        execute(command)
        executable = next(p for p in (build / "flatlang.exe", build / "Release/flatlang.exe",
                                      build / "flatlang", build / "Release/flatlang") if p.is_file())
        project = root / "project"
        project.mkdir()
        for role in ("data", "core", "code"):
            (project / f"{role}.flang").write_text("", encoding="utf-8")
        (project / "linker").write_text(
            "DATA data.flang\nCORE core.flang\nORCH orch.flang\nCODE code.flang\n", encoding="utf-8")
        (project / "orch.flang").write_text("#AUTO_937\n", encoding="utf-8")
        execute([executable, project / "linker", "-o", project / "out.bin"], cwd=project)
        assert (project / "auto.bin").read_bytes() == b""
        assert (project / "out.bin").read_bytes() == b""
        (project / "orch.flang").write_text("#HEADER_ONLY\n", encoding="utf-8")
        hidden = subprocess.run([str(executable), str(project / "linker"), "-o",
                                 str(project / "out.bin")], cwd=project,
                                capture_output=True, timeout=15)
        assert hidden.returncode == 1 and not (project / "header.bin").exists()
        # Exposing an existing function by editing main.h alone must also work.
        header.write_text(header.read_text(encoding="utf-8").replace(
            "#endif", "void HEADER_ONLY(FlContext *);\n#endif"), encoding="utf-8")
        execute(command)
        (project / "orch.flang").write_text("#HEADER_ONLY\n", encoding="utf-8")
        execute([executable, project / "linker", "-o", project / "out.bin"], cwd=project)
        assert (project / "header.bin").read_bytes() == b""
        assert fingerprint == hashlib.sha256(engine.read_bytes()).digest()
    print("Native discovery OK: new .c + header export, and header-only export; engine unchanged.")


if __name__ == "__main__":
    main()
