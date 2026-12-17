"""Linker de archivos FlatLang: DATA, CORE, ORCH y CODE."""

import argparse
from pathlib import Path
import sys

from core import Compilation, FlatLangError, LINK_ORDER, compile_sources
from core.source import strip_comment
from core.errors import ForcedError
from native_stdio import printf_error
from core.fmem_writer import build_memory


def read_linker(linker_path: Path) -> tuple[list[tuple[str, Path]], list[Path]]:
    """Lee el manifiesto y resuelve rutas relativas junto al propio linker."""
    entries: list[tuple[str, Path]] = []
    used_paths = [linker_path.resolve()]
    with linker_path.open("r", encoding="utf-8") as linker:
        for line_number, original in enumerate(linker, 1):
            line = strip_comment(original)
            if not line:
                continue
            tokens = line.split()
            expected_index = len(entries)
            if expected_index >= len(LINK_ORDER):
                raise FlatLangError(f"linker, línea {line_number}: sobran entradas")
            expected_role = LINK_ORDER[expected_index]
            if len(tokens) != 2 or tokens[0] != expected_role:
                raise FlatLangError(
                    f"linker, línea {line_number}: se esperaba {expected_role} ruta"
                )
            source_path = (linker_path.parent / tokens[1]).resolve()
            if source_path in used_paths:
                raise FlatLangError(f"linker, línea {line_number}: ruta repetida: {tokens[1]}")
            used_paths.append(source_path)
            entries.append((expected_role, source_path))

    if len(entries) != len(LINK_ORDER):
        expected_role = LINK_ORDER[len(entries)]
        raise FlatLangError(f"linker: falta la entrada {expected_role} ruta")
    return entries, [linker_path.resolve(), *(path for _, path in entries)]


def link_project(linker_path: Path) -> tuple[Compilation, list[Path]]:
    entries, input_paths = read_linker(linker_path)
    sources: list[list[str]] = []
    for _, source_path in entries:
        with source_path.open("r", encoding="utf-8") as source:
            sources.append(list(source))
    return compile_sources(*sources, base_dir=entries[2][1].parent,
                           dependencies=input_paths), input_paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs",
        nargs="*",
        type=Path,
        help="linker, o fuentes de tablas con --build-mem",
    )
    parser.add_argument("-o", "--output", type=Path, help="ruta del binario de salida")
    parser.add_argument("--build-mem", action="store_true", help="compilar solo tablas a un paquete .fmem")
    args = parser.parse_args()
    if args.build_mem:
        if not args.inputs or args.output is None:
            parser.error("--build-mem requiere fuentes y -o paquete.fmem")
        try:
            package = build_memory(args.inputs)
            if args.output.resolve() in [path.resolve() for path in args.inputs]:
                parser.error("el binario de salida debe ser distinto de los archivos de entrada")
            args.output.write_bytes(package)
        except (OSError, UnicodeDecodeError, FlatLangError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"FMEM: {len(package)} bytes escritos en {args.output}")
        return 0
    if len(args.inputs) > 1:
        parser.error("se esperaba un solo linker")
    linker = args.inputs[0] if args.inputs else Path.cwd() / "example" / "linker"
    output_path = args.output if args.output is not None else linker.parent / "flang.bin"

    try:
        compilation, input_paths = link_project(linker)
        if output_path.resolve() in input_paths:
            parser.error("el binario de salida debe ser distinto de los archivos del linker")
        binary = compilation.binary()
        output_path.write_bytes(binary.data)
    except ForcedError as exc:
        printf_error(f"Error: {exc}")
        return 1
    except (OSError, UnicodeDecodeError, FlatLangError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Link order: {' -> '.join(LINK_ORDER)}; "
        f"{compilation.pushed.bit_length} bits de DATA; "
        f"{compilation.code.bit_length} bits de CODE; "
        f"{len(binary.data)} bytes escritos en {output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
