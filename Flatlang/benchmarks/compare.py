"""Benchmark complete C/Lite compilations with identical large table projects."""

import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIB = 1024 * 1024


def geometry(value):
    try:
        tables, rows = (int(part) for part in value.lower().split("x"))
        if min(tables, rows) < 1:
            raise ValueError
        return tables, rows
    except ValueError:
        raise argparse.ArgumentTypeError("use tables x rows, for example 10x100000")


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_digest(base, files):
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(base).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def make_project(folder, table_count, rows, queries):
    """Generation and expected bytes are outside all measured intervals."""
    folder.mkdir(parents=True)
    (folder / "data.flang").write_text("", encoding="utf-8")
    (folder / "core.flang").write_text("EMISOR WORD 0000000000000000\n", encoding="utf-8")
    with (folder / "orquestador.flang").open("w", encoding="utf-8", newline="\n") as stream:
        for table in range(table_count):
            stream.write(f"@TABLE T{table}\n| name | bits | group | flag |\n")
            for row in range(rows):
                value = (row + table * 257) & 65535
                stream.write(f"| key_{row:08d} | 0x{value:04X} | group_{row % 16} | {row & 1} |\n")
            stream.write("@END\n")
        for table in range(table_count):
            stream.write(f"RULE Encode{table}:\nIFSLOT $T{table}.name\nPUT ?bits\n"
                         "ELSESLOT\nWORD 0xFFFF\nENDIFSLOT\n")
    expected = bytearray()
    with (folder / "code.flang").open("w", encoding="utf-8", newline="\n") as stream:
        for query in range(queries):
            table = query % table_count
            row = ((query // table_count) * 7919) % rows
            if (query // table_count) % 10 == 9:
                key, value = f"missing_{query:08d}", 65535
            else:
                key, value = f"key_{row:08d}", (row + table * 257) & 65535
            stream.write(f"Encode{table} {key}\n")
            expected.extend(value.to_bytes(2, "big"))
    (folder / "empty.flang").write_text("", encoding="utf-8")
    for mode, code in (("load", "empty.flang"), ("compile", "code.flang")):
        (folder / f"linker-{mode}").write_text(
            "DATA data.flang\nCORE core.flang\nORCH orquestador.flang\n" + f"CODE {code}\n",
            encoding="utf-8", newline="\n",
        )
    return hashlib.sha256(expected).hexdigest()


def measure(command, linker, output, timeout):
    started = perf_counter()
    completed = subprocess.run(
        [*command, str(linker), str(output)], capture_output=True, text=True,
        encoding="utf-8", timeout=timeout,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"},
    )
    process_seconds = perf_counter() - started
    if completed.returncode:
        raise RuntimeError(f"Worker failed ({completed.returncode}): {completed.stderr}")
    result = json.loads(completed.stdout)
    for key in ("compile_seconds", "cpu_seconds", "peak_rss_bytes", "baseline_peak_rss_bytes"):
        if not math.isfinite(result[key]) or result[key] < 0:
            raise RuntimeError(f"Invalid resource measurement: {result}")
    if result["peak_rss_bytes"] < result["baseline_peak_rss_bytes"]:
        raise RuntimeError("Peak RSS counter went backwards")
    result["process_seconds"] = process_seconds
    result["sha256"] = sha256(output)
    return result


def metadata(native):
    result = {
        "created": datetime.now().astimezone().isoformat(),
        "platform": platform.platform(), "machine": platform.machine(),
        "processor": platform.processor(), "logical_cpus": os.cpu_count(),
        "python": sys.version, "native_worker": str(native),
        "native_worker_sha256": sha256(native),
        "source_tree_sha256": {
            "c": source_digest(ROOT / "Flatlang", [
                *(ROOT / "Flatlang/src").glob("*.c"), *(ROOT / "Flatlang/src").glob("*.h"),
                *(ROOT / "Flatlang/include").glob("*.h"), ROOT / "Flatlang/CMakeLists.txt",
            ]),
            "lite": source_digest(ROOT / "FlatlangLite", [
                *(ROOT / "FlatlangLite/core").glob("*.py"),
                ROOT / "FlatlangLite/main.py", ROOT / "FlatlangLite/native_stdio.py",
            ]),
        },
        "memory_metric": "OS process peak resident working set, bytes; includes runtime baseline",
        "timing": "File reads, parsing, table/index construction, rule execution and binary assembly; "
                  "excludes imports, process startup, output write and release",
        "cache": "One or more unmeasured warmups per implementation; warm filesystem cache",
        "execution": "Sequential fresh processes; implementation order alternates per repetition",
    }
    for name, command in (
        ("compiler", ["gcc", "--version"]),
        ("git_head", ["git", "rev-parse", "HEAD"]),
    ):
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, errors="replace")
        result[name] = completed.stdout.splitlines()[0] if completed.returncode == 0 else "unavailable"
    cache = native.parent / "CMakeCache.txt"
    if cache.exists():
        result["cmake_flags"] = [
            line for line in cache.read_text(encoding="utf-8").splitlines()
            if line.startswith(("CMAKE_BUILD_TYPE:", "CMAKE_C_COMPILER:", "CMAKE_C_FLAGS_RELEASE:"))
        ]
    if os.name == "nt":
        completed = subprocess.run([
            "powershell", "-NoProfile", "-Command",
            "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1; "
            "$ram = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory; "
            "@{cpu=$cpu.Name;physical_cores=$cpu.NumberOfCores;ram_bytes=$ram} | ConvertTo-Json -Compress",
        ], capture_output=True, text=True, errors="replace")
        if completed.returncode == 0:
            result["hardware"] = json.loads(completed.stdout)
    return result


def summarize(samples):
    groups = {}
    for sample in samples:
        key = (sample["case"], sample["mode"], sample["engine"])
        groups.setdefault(key, []).append(sample)
    result = []
    for (case, mode, engine), group in groups.items():
        row = {key: group[0][key] for key in ("tables", "rows_per_table", "total_rows", "queries", "source_bytes")}
        row.update(case=case, mode=mode, engine=engine, samples=len(group))
        for name in ("compile_seconds", "cpu_seconds", "process_seconds", "peak_rss_bytes", "baseline_peak_rss_bytes"):
            values = [sample[name] for sample in group]
            row[name] = statistics.median(values)
            row[name + "_min"] = min(values)
            row[name + "_max"] = max(values)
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
        "# Benchmark FlatLang C / FlatlangLite", "",
        f"Fecha: {report['environment']['created']}.", "",
        f"{report['runs']} repeticiones medidas por caso; calentamientos por implementación: {report['warmups']}. "
        "Medianas; compilaciones secuenciales en procesos nuevos.", "",
        "La carga analiza tablas y reglas sin ejecutar CODE. La compilación agrega "
        f"{report['queries']:,} instrucciones con búsquedas (90% aciertos y 10% fallos), "
        "creación de índices al primer uso y emisión de 16 bits por instrucción.", "",
        "El tiempo incluye lectura, análisis, índices, ejecución y composición del binario. "
        "Excluye inicio del proceso, imports, escritura y liberación. "
        "La memoria es la mediana del pico residente de cada proceso completo, incluido su runtime; "
        "MiB = 1.048.576 bytes. Archivos precalentados; sin vaciar la caché del sistema.", "",
        "| Tablas × filas | Modo | C (s) | Lite (s) | Aceleración | C (MiB) | Lite (MiB) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    by_key = {(row["case"], row["mode"], row["engine"]): row for row in rows}
    for case, mode, engine in by_key:
        if engine != "c" or (case, mode, "lite") not in by_key:
            continue
        c, lite = by_key[(case, mode, "c")], by_key[(case, mode, "lite")]
        label = "carga" if mode == "load" else "compilación"
        lines.append(f"| {c['tables']} × {c['rows_per_table']:,} | {label} | "
                     f"{c['compile_seconds']:.4f} | {lite['compile_seconds']:.4f} | "
                     f"{lite['compile_seconds'] / c['compile_seconds']:.2f}× | "
                     f"{c['peak_rss_bytes'] / MIB:.1f} | {lite['peak_rss_bytes'] / MIB:.1f} |")
    state = "completo" if report["status"] == "complete" else report["status"]
    lines.extend(["", "Cada muestra verifica tamaño, longitud en bits y SHA-256 contra "
                  "una salida esperada calculada por el generador.", "",
                  f"[Muestras JSON]({path.name}) · [Resumen CSV]({path.with_suffix('.csv').name}).", "",
                  "Estado: " + state + ".", "",
                  "Entorno:", "", "```json",
                  json.dumps(report["environment"], indent=2, ensure_ascii=False), "```", ""])
    path.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--cases", type=geometry, nargs="+", default=[(1, 10000), (1, 100000), (1, 500000), (10, 100000)])
    parser.add_argument("--queries", type=positive, default=100000)
    parser.add_argument("--runs", type=positive, default=5)
    parser.add_argument("--warmups", type=positive, default=1)
    parser.add_argument("--timeout", type=positive, default=300)
    parser.add_argument("--modes", choices=("load", "compile"), nargs="+", default=["load", "compile"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    native = args.native.resolve()
    if not native.is_file():
        parser.error(f"Native worker missing: {native}")
    commands = {"c": [str(native)], "lite": [sys.executable, "-B", str(HERE / "lite_worker.py")]}
    report = {
        "environment": metadata(native), "runs": args.runs, "warmups": args.warmups,
        "queries": args.queries, "cases": args.cases, "modes": args.modes,
        "status": "running", "samples": [],
    }
    try:
        with TemporaryDirectory(prefix="flatlang-bench-") as temporary:
            for tables, rows in args.cases:
                case = f"{tables}x{rows}"
                folder = Path(temporary) / case
                print(f"Generating {case}, four columns...", flush=True)
                expected = make_project(folder, tables, rows, args.queries)
                for mode in args.modes:
                    linker = folder / f"linker-{mode}"
                    queries = args.queries if mode == "compile" else 0
                    wanted_hash = expected if queries else hashlib.sha256(b"").hexdigest()
                    sources = ("data.flang", "core.flang", "orquestador.flang",
                               "code.flang" if queries else "empty.flang", f"linker-{mode}")
                    source_bytes = sum((folder / name).stat().st_size for name in sources)
                    for iteration in range(args.warmups + args.runs):
                        order = ("c", "lite") if iteration % 2 == 0 else ("lite", "c")
                        for engine in order:
                            measured = measure(commands[engine], linker, folder / f"{engine}.bin", args.timeout)
                            if (measured["sha256"] != wanted_hash or measured["bit_count"] != queries * 16
                                    or measured["byte_count"] != queries * 2):
                                raise RuntimeError(f"Binary mismatch: {case} {mode} {engine}: {measured}")
                            phase = "warmup" if iteration < args.warmups else str(iteration - args.warmups + 1)
                            print(f"{case} {mode} {phase} {engine}: {measured['compile_seconds']:.4f}s, "
                                  f"{measured['peak_rss_bytes'] / MIB:.1f} MiB", flush=True)
                            if iteration >= args.warmups:
                                report["samples"].append({
                                    "case": case, "tables": tables, "rows_per_table": rows,
                                    "total_rows": tables * rows, "mode": mode, "queries": queries,
                                    "engine": engine, "run": iteration - args.warmups + 1,
                                    "source_bytes": source_bytes, **measured,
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
