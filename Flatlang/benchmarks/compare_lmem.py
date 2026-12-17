"""Repeat the original table workloads with text/LMEM in C and FlatlangLite."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from compare import HERE, MIB, geometry, make_project, measure, metadata, positive, sha256


CONFIGURATIONS = (("c", "text"), ("c", "lmem"), ("lite", "text"), ("lite", "lmem"))
METRICS = ("compile_seconds", "cpu_seconds", "process_seconds",
           "peak_rss_bytes", "baseline_peak_rss_bytes")


def prepare(folder, tables, rows, queries, compiler, timeout):
    # Reuse the exact original source generator, including its query sequence.
    expected = make_project(folder, tables, rows, queries)
    table_source = folder / "tables.flang"
    rules = []
    in_rules = False
    with (folder / "orquestador.flang").open("r", encoding="utf-8") as source:
        with table_source.open("w", encoding="utf-8", newline="\n") as output:
            for line in source:
                if line.startswith("RULE "):
                    in_rules = True
                if in_rules:
                    rules.append(line)
                else:
                    output.write(line)
    package = folder / "tables.fmem"
    started = perf_counter()
    completed = subprocess.run(
        [str(compiler), "--build-mem", str(table_source), "-o", str(package)],
        capture_output=True, text=True, encoding="utf-8", timeout=timeout,
    )
    generation_seconds = perf_counter() - started
    if completed.returncode:
        raise RuntimeError(f"Package generation failed: {completed.stderr}")
    with package.open("rb") as source:
        if source.read(8) != b"FLMEM\0\r\n":
            raise RuntimeError("Package generator returned an invalid signature")
    (folder / "orquestador-lmem.flang").write_text(
        'LMEM "tables.fmem"\n' + "".join(rules), encoding="utf-8", newline="\n",
    )
    for mode, code in (("load", "empty.flang"), ("compile", "code.flang")):
        (folder / f"linker-lmem-{mode}").write_text(
            "DATA data.flang\nCORE core.flang\nORCH orquestador-lmem.flang\n"
            + f"CODE {code}\n", encoding="utf-8", newline="\n",
        )
    return expected, {
        "case": f"{tables}x{rows}", "tables": tables, "rows_per_table": rows,
        "total_rows": tables * rows, "table_columns": 4, "packages": 1,
        "table_text_bytes": table_source.stat().st_size,
        "package_bytes": package.stat().st_size,
        "table_text_sha256": sha256(table_source), "package_sha256": sha256(package),
        "code_sha256": sha256(folder / "code.flang"),
        "expected_output_sha256": expected,
        "package_generation_process_seconds": generation_seconds,
    }


def summarize(samples):
    groups = {}
    for sample in samples:
        key = tuple(sample[name] for name in ("case", "mode", "engine", "storage"))
        groups.setdefault(key, []).append(sample)
    result = []
    for (case, mode, engine, storage), group in groups.items():
        row = {name: group[0][name] for name in (
            "tables", "rows_per_table", "total_rows", "queries",
            "primary_source_bytes", "source_bytes", "package_bytes",
        )}
        row.update(case=case, mode=mode, engine=engine, storage=storage, samples=len(group))
        for metric in METRICS:
            values = [sample[metric] for sample in group]
            row[metric] = statistics.median(values)
            row[metric + "_min"] = min(values)
            row[metric + "_max"] = max(values)
        result.append(row)
    return result


def save(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    report["summary"] = summarize(report["samples"])
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = report["summary"]
    if rows:
        with path.with_suffix(".csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    lines = [
        "# Benchmark texto / LMEM: FlatLang C y FlatlangLite", "",
        f"Fecha: {report['environment']['created']}.", "",
        f"Medianas de {report['runs']} muestras por variante; "
        f"{report['warmups']} calentamientos por variante y modo. "
        "Procesos nuevos y secuenciales; orden rotado entre las cuatro variantes.", "",
        "Se reutiliza el generador del benchmark original: tablas de cuatro columnas, "
        f"{report['queries']:,} consultas por proyecto, 90% de aciertos y 10% de fallos "
        "en cada tabla, con dos bytes emitidos por instrucción. "
        "Se vuelven a medir las tablas de texto con las versiones actuales de los compiladores.", "",
        "El tiempo incluye lectura, análisis o validación FMEM, índices, reglas y composición "
        "del binario. Excluye inicio del proceso, imports, escritura y liberación. "
        "La generación previa del paquete queda fuera del intervalo medido. "
        "La memoria es la mediana del pico residente del proceso completo, incluido su runtime; "
        "MiB = 1.048.576 bytes. Caché de archivos caliente, sin afinidad ni prioridad especial.", "",
        "Cada caso usa un paquete con todas sus tablas. FMEM contiene índices de las cuatro "
        "columnas y el lector valida todos. En texto los índices son diferidos: ninguno "
        "en carga y solo la columna de claves en compilación. Esta es una comparación "
        "del comportamiento real de ambas rutas, incluida esa diferencia.", "",
    ]
    by = {(row["case"], row["mode"], row["engine"], row["storage"]): row for row in rows}
    for mode in report["modes"]:
        label = "Compilación con consultas" if mode == "compile" else "Carga con CODE vacío"
        lines.extend([
            "## " + label, "",
            "| Tablas × filas | Motor | Texto (s) | LMEM (s) | Texto / LMEM | Texto (MiB) | LMEM (MiB) |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for tables, count in report["cases"]:
            case = f"{tables}x{count}"
            for engine in ("c", "lite"):
                text = by.get((case, mode, engine, "text"))
                memory = by.get((case, mode, engine, "lmem"))
                if not text or not memory:
                    continue
                title = "C" if engine == "c" else "FlatlangLite"
                lines.append(
                    f"| {tables} × {count:,} | {title} | {text['compile_seconds']:.4f} | "
                    f"{memory['compile_seconds']:.4f} | "
                    f"{text['compile_seconds'] / memory['compile_seconds']:.2f}× | "
                    f"{text['peak_rss_bytes'] / MIB:.1f} | {memory['peak_rss_bytes'] / MIB:.1f} |"
                )
        lines.extend(["", "Un cociente mayor que 1 indica que LMEM tarda menos; "
                      "uno menor que 1 indica que tarda más.", ""])
    lines.extend([
        "## Archivos preparados", "",
        "| Tablas × filas | Tablas de texto (MiB) | Paquete (MiB) | Generación previa (s) |",
        "| --- | ---: | ---: | ---: |",
    ])
    for item in report["packages"]:
        lines.append(
            f"| {item['tables']} × {item['rows_per_table']:,} | "
            f"{item['table_text_bytes'] / MIB:.2f} | {item['package_bytes'] / MIB:.2f} | "
            f"{item['package_generation_process_seconds']:.3f} |"
        )
    state = "completo" if report["status"] == "complete" else report["status"]
    lines.extend([
        "", "La generación previa se hizo una vez con la CLI C e incluye el proceso completo; "
        "es un dato de preparación, sin repeticiones. Las cuatro variantes comparten el "
        "mismo paquete y las mismas instrucciones. No se suma este tiempo a la compilación.", "",
        "Cada muestra valida SHA-256, bytes y longitud en bits contra una salida calculada "
        "por el generador. Los modos de carga deben producir un binario vacío.", "",
        f"[Muestras JSON]({path.name}) · [Resumen CSV]({path.with_suffix('.csv').name}).", "",
        "Estado: " + state + ".", "", "## Entorno", "", "```json",
        json.dumps(report["environment"], indent=2, ensure_ascii=False), "```", "",
    ])
    path.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cases", type=geometry, nargs="+",
                        default=[(1, 10000), (1, 100000), (1, 500000), (10, 100000)])
    parser.add_argument("--queries", type=positive, default=100000)
    parser.add_argument("--runs", type=positive, default=5)
    parser.add_argument("--warmups", type=positive, default=1)
    parser.add_argument("--timeout", type=positive, default=600)
    parser.add_argument("--modes", choices=("load", "compile"), nargs="+", default=["load", "compile"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    native, compiler = args.native.resolve(), args.compiler.resolve()
    if not native.is_file() or not compiler.is_file():
        parser.error("Native worker and compiler must exist")
    commands = {"c": [str(native)], "lite": [sys.executable, "-B", str(HERE / "lite_worker.py")]}
    environment = metadata(native)
    reference_path = HERE / "results/windows-2026-12-16.json"
    reference_hashes = {}
    if reference_path.is_file():
        reference = json.loads(reference_path.read_text(encoding="utf-8"))
        if reference["queries"] == args.queries:
            reference_hashes = {sample["case"]: sample["sha256"]
                                for sample in reference["samples"] if sample["mode"] == "compile"}
            environment["reference_report"] = {
                "path": str(reference_path), "sha256": sha256(reference_path),
                "check": "Generated output SHA-256 must match the original benchmark for the same case",
            }
    environment.update({
        "compiler_executable_sha256": sha256(compiler),
        "benchmark_sources_sha256": {
            path.name: sha256(path) for path in (
                HERE / "compare.py", Path(__file__), HERE / "native_worker.c", HERE / "lite_worker.py",
            )
        },
        "execution": "Sequential fresh processes; cyclic rotation of C/text, C/LMEM, Lite/text, Lite/LMEM",
        "package_generation": "One native CLI process before measurements; same package for both readers",
        "fmem_validation": "Full current loader validation is included; prepared indexes on all four columns",
    })
    report = {
        "environment": environment, "runs": args.runs, "warmups": args.warmups,
        "queries": args.queries, "cases": args.cases, "modes": args.modes,
        "status": "running", "packages": [], "samples": [],
    }
    try:
        with TemporaryDirectory(prefix="flatlang-lmem-bench-") as temporary:
            for tables, rows in args.cases:
                case = f"{tables}x{rows}"
                folder = Path(temporary) / case
                print(f"Preparing {case}: original text workload and compiled package...", flush=True)
                expected, details = prepare(folder, tables, rows, args.queries, compiler, args.timeout)
                if case in reference_hashes and expected != reference_hashes[case]:
                    raise RuntimeError(f"Workload changed from original benchmark: {case}")
                report["packages"].append(details)
                print(f"{case}: text {details['table_text_bytes'] / MIB:.2f} MiB, "
                      f"FMEM {details['package_bytes'] / MIB:.2f} MiB", flush=True)
                save(args.output, report)
                for mode in args.modes:
                    queries = args.queries if mode == "compile" else 0
                    wanted_hash = expected if queries else hashlib.sha256(b"").hexdigest()
                    for iteration in range(args.warmups + args.runs):
                        shift = (iteration - args.warmups) % len(CONFIGURATIONS)
                        order = CONFIGURATIONS[shift:] + CONFIGURATIONS[:shift]
                        for engine, storage in order:
                            suffix = f"lmem-{mode}" if storage == "lmem" else mode
                            linker = folder / f"linker-{suffix}"
                            output = folder / f"{engine}-{storage}.bin"
                            sample = measure(commands[engine], linker, output, args.timeout)
                            if (sample["sha256"] != wanted_hash or sample["bit_count"] != queries * 16
                                    or sample["byte_count"] != queries * 2):
                                raise RuntimeError(f"Binary mismatch: {case} {mode} {engine}/{storage}: {sample}")
                            phase = "warmup" if iteration < args.warmups else str(iteration - args.warmups + 1)
                            print(f"{case} {mode} {phase} {engine}/{storage}: "
                                  f"{sample['compile_seconds']:.4f}s, {sample['peak_rss_bytes'] / MIB:.1f} MiB",
                                  flush=True)
                            if iteration >= args.warmups:
                                orch = "orquestador-lmem.flang" if storage == "lmem" else "orquestador.flang"
                                inputs = ("data.flang", "core.flang", orch,
                                          "code.flang" if queries else "empty.flang", linker.name)
                                primary = sum((folder / name).stat().st_size for name in inputs)
                                package_size = details["package_bytes"] if storage == "lmem" else 0
                                report["samples"].append({
                                    "case": case, "tables": tables, "rows_per_table": rows,
                                    "total_rows": tables * rows, "mode": mode, "queries": queries,
                                    "engine": engine, "storage": storage,
                                    "run": iteration - args.warmups + 1,
                                    "primary_source_bytes": primary, "package_bytes": package_size,
                                    "source_bytes": primary + package_size, **sample,
                                })
                            save(args.output, report)
        report["status"] = "complete"
    except BaseException as exc:
        report["status"] = f"failed: {type(exc).__name__}: {exc}"
        raise
    finally:
        save(args.output, report)
    print(f"Report: {args.output.with_suffix('.md')}", flush=True)


if __name__ == "__main__":
    main()
