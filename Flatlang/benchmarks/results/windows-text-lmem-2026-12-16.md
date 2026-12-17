# Benchmark texto / LMEM: FlatLang C y FlatlangLite

Fecha: 2026-12-16T20:49:19.381784-06:00.

Medianas de 5 muestras por variante; 1 calentamientos por variante y modo. Procesos nuevos y secuenciales; orden rotado entre las cuatro variantes.

Se reutiliza el generador del benchmark original: tablas de cuatro columnas, 100,000 consultas por proyecto, 90% de aciertos y 10% de fallos en cada tabla, con dos bytes emitidos por instrucción. Se vuelven a medir las tablas de texto con las versiones actuales de los compiladores.

El tiempo incluye lectura, análisis o validación FMEM, índices, reglas y composición del binario. Excluye inicio del proceso, imports, escritura y liberación. La generación previa del paquete queda fuera del intervalo medido. La memoria es la mediana del pico residente del proceso completo, incluido su runtime; MiB = 1.048.576 bytes. Caché de archivos caliente, sin afinidad ni prioridad especial.

Cada caso usa un paquete con todas sus tablas. FMEM contiene índices de las cuatro columnas y el lector valida todos. En texto los índices son diferidos: ninguno en carga y solo la columna de claves en compilación. Esta es una comparación del comportamiento real de ambas rutas, incluida esa diferencia.

## Carga con CODE vacío

| Tablas × filas | Motor | Texto (s) | LMEM (s) | Texto / LMEM | Texto (MiB) | LMEM (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 × 10,000 | C | 0.0172 | 0.0155 | 1.11× | 9.5 | 6.2 |
| 1 × 10,000 | FlatlangLite | 0.2084 | 0.7841 | 0.27× | 22.4 | 20.2 |
| 1 × 100,000 | C | 0.1893 | 0.1322 | 1.43× | 45.3 | 17.8 |
| 1 × 100,000 | FlatlangLite | 2.5940 | 7.0543 | 0.37× | 53.8 | 31.7 |
| 1 × 500,000 | C | 0.8550 | 0.8304 | 1.03× | 216.8 | 53.1 |
| 1 × 500,000 | FlatlangLite | 11.2200 | 34.2641 | 0.33× | 190.2 | 67.0 |
| 10 × 100,000 | C | 1.2947 | 1.1115 | 1.16× | 445.2 | 72.3 |
| 10 × 100,000 | FlatlangLite | 19.6886 | 54.2441 | 0.36× | 362.9 | 86.2 |

Un cociente mayor que 1 indica que LMEM tarda menos; uno menor que 1 indica que tarda más.

## Compilación con consultas

| Tablas × filas | Motor | Texto (s) | LMEM (s) | Texto / LMEM | Texto (MiB) | LMEM (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 × 10,000 | C | 0.2033 | 0.2188 | 0.93× | 78.6 | 73.5 |
| 1 × 10,000 | FlatlangLite | 5.4100 | 5.4199 | 1.00× | 30.3 | 28.0 |
| 1 × 100,000 | C | 0.3896 | 0.3505 | 1.11× | 121.9 | 85.0 |
| 1 × 100,000 | FlatlangLite | 8.4186 | 10.6949 | 0.79× | 68.8 | 39.4 |
| 1 × 500,000 | C | 1.3354 | 1.0181 | 1.31× | 317.4 | 120.4 |
| 1 × 500,000 | FlatlangLite | 24.3577 | 38.5726 | 0.63× | 231.8 | 74.7 |
| 10 × 100,000 | C | 2.0702 | 1.4788 | 1.40× | 594.1 | 139.6 |
| 10 × 100,000 | FlatlangLite | 44.2893 | 59.9474 | 0.74× | 441.3 | 93.9 |

Un cociente mayor que 1 indica que LMEM tarda menos; uno menor que 1 indica que tarda más.

## Archivos preparados

| Tablas × filas | Tablas de texto (MiB) | Paquete (MiB) | Generación previa (s) |
| --- | ---: | ---: | ---: |
| 1 × 10,000 | 0.39 | 1.38 | 0.067 |
| 1 × 100,000 | 3.85 | 12.91 | 0.439 |
| 1 × 500,000 | 19.25 | 48.28 | 1.905 |
| 10 × 100,000 | 38.51 | 67.38 | 3.770 |

La generación previa se hizo una vez con la CLI C e incluye el proceso completo; es un dato de preparación, sin repeticiones. Las cuatro variantes comparten el mismo paquete y las mismas instrucciones. No se suma este tiempo a la compilación.

Cada muestra valida SHA-256, bytes y longitud en bits contra una salida calculada por el generador. Los modos de carga deben producir un binario vacío.

[Muestras JSON](windows-text-lmem-2026-12-16.json) · [Resumen CSV](windows-text-lmem-2026-12-16.csv).

Estado: completo.

## Entorno

```json
{
  "created": "2026-12-16T20:49:19.381784-06:00",
  "platform": "Windows-10-10.0.19045-SP0",
  "machine": "AMD64",
  "processor": "Intel64 Family 6 Model 60 Stepping 3, GenuineIntel",
  "logical_cpus": 4,
  "python": "3.14.7 (tags/v3.14.7:823f032, Aug  5 2026, 10:51:32) [MSC v.1944 64 bit (AMD64)]",
  "native_worker": "C:\\Users\\Kentucky\\Desktop\\Flatlang\\Flatlang\\build\\flatlang_bench.exe",
  "native_worker_sha256": "5c0ccb61b4a59053e3da1083ff7d02d62d95003d6dc306afaa679c8a6c3fbe0b",
  "source_tree_sha256": {
    "c": "8f358fde9b92850273a1823471d45266663178605c9eedc6ab1e6c28b6d60e30",
    "lite": "26e6b04f990081d2d05b5d49614a992ae64bc77ab6721a2d6cecd32b13ccdd1c"
  },
  "memory_metric": "OS process peak resident working set, bytes; includes runtime baseline",
  "timing": "File reads, parsing, table/index construction, rule execution and binary assembly; excludes imports, process startup, output write and release",
  "cache": "One or more unmeasured warmups per implementation; warm filesystem cache",
  "execution": "Sequential fresh processes; cyclic rotation of C/text, C/LMEM, Lite/text, Lite/LMEM",
  "compiler": "gcc (Rev5, Built by MSYS2 project) 16.1.0",
  "git_head": "e752b57c7888e7a38b3dc0bc5416a3ba6b15edce",
  "cmake_flags": [
    "CMAKE_BUILD_TYPE:STRING=Release",
    "CMAKE_C_COMPILER:UNINITIALIZED=gcc",
    "CMAKE_C_FLAGS_RELEASE:STRING=-O3 -DNDEBUG"
  ],
  "hardware": {
    "physical_cores": 2,
    "cpu": "Intel(R) Core(TM) i3-4150 CPU @ 3.50GHz",
    "ram_bytes": 11737501696
  },
  "reference_report": {
    "path": "C:\\Users\\Kentucky\\Desktop\\Flatlang\\Flatlang\\benchmarks\\results\\windows-2026-12-16.json",
    "sha256": "e5299c0a80db6ae97c9042ee18287f899498e6553c9ca08ecc796b5ebf650f22",
    "check": "Generated output SHA-256 must match the original benchmark for the same case"
  },
  "compiler_executable_sha256": "b89775cc218fccd267d7786d56d3e7cc7e25130ae6d016f2920b149bc733f6cb",
  "benchmark_sources_sha256": {
    "compare.py": "b4ffef5202258e7ccbfc810c2140f6b33c6a0e7f342196ea7ca5fab20e954ded",
    "compare_lmem.py": "062d1bad973d1c86732102b5f7c6cbd028fece42ec91fd08e0882c12603cf26a",
    "native_worker.c": "84acc9d70e3fe83d7f4f7d133d58e34b4566bbf9d6442dd164e59bdcae0019a0",
    "lite_worker.py": "f43baa2b8d46e0e62d7c2c418e1991ae576ebc7c89e02c2ec69776c8b68a24e9"
  },
  "package_generation": "One native CLI process before measurements; same package for both readers",
  "fmem_validation": "Full current loader validation is included; prepared indexes on all four columns"
}
```
