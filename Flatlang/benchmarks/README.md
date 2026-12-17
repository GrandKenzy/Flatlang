# Benchmark C / FlatlangLite

Compara compilaciones completas de proyectos idénticos mediante procesos nuevos,
sin modificar los compiladores. El worker nativo enlaza `flatlang_core`; el worker
de Python llama `link_project` y compone el binario. La generación de fuentes y
la comprobación de resultados se realizan fuera del intervalo medido.

Desde la raíz del repositorio:

```powershell
cmake -S Flatlang -B Flatlang/build -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release -DFL_BUILD_BENCHMARKS=ON
cmake --build Flatlang/build --target flatlang_bench --parallel
python -B Flatlang/benchmarks/compare.py --native Flatlang/build/flatlang_bench.exe --cases 1x10000 1x100000 1x500000 10x100000 --queries 100000 --runs 5 --warmups 1 --output Flatlang/benchmarks/results/windows-2026-12-16.json
```

Cada tabla contiene cuatro columnas: clave, hexadecimal de 16 bits, grupo y
bandera de un bit. Los valores y las consultas son deterministas. Las consultas
recorren las tablas por turnos y distribuyen 90% de aciertos y 10% de fallos en
cada tabla. Una coincidencia emite el hexadecimal de la fila; el caso alternativo
emite `0xFFFF`. Cada instrucción genera exactamente dos bytes.
Las consultas indexan una columna de cada tabla: la clave.

Hay dos modos:

- `load`: lee las fuentes y analiza tablas y reglas; CODE está vacío y los índices
  de búsqueda por columna permanecen sin construir.
- `compile`: agrega las instrucciones de CODE, la construcción de índices al primer
  uso, búsquedas, ejecución de reglas y composición del binario.

Los tiempos incluyen lectura de fuentes, análisis, construcción de estructuras y
composición del resultado. Excluyen inicio del proceso, imports de Python,
escritura del binario y liberación de estructuras. La diferencia entre los modos
incluye tanto el procesamiento de CODE como la construcción y consulta de índices;
no se presenta como una medición aislada del coste por búsqueda.

La memoria es el pico residente del proceso, incluidos runtime, fuentes, índices,
estructuras temporales y salida. En Windows ambos workers consultan
`GetProcessMemoryInfo().PeakWorkingSetSize` antes y después de compilar. No se usa
`tracemalloc` ni una biblioteca C cargada dentro de un proceso Python para medir C.
El campo `baseline_peak_rss_bytes` registra el pico previo a la compilación;
`peak_rss_bytes` conserva el pico absoluto. El worker incluye un adaptador POSIX
basado en `getrusage`, pendiente de validación fuera de Windows.

Se ejecuta un calentamiento sin registrar por implementación y caso. Luego se
alternan los órdenes C/Python y Python/C en las repeticiones, siempre de manera
secuencial. La caché de archivos está caliente; no se fija afinidad ni prioridad
de CPU. Los procesos se ejecutan con sus opciones normales de memoria y GC.

El informe presenta la mediana del tiempo y de los picos de memoria de cada grupo.
Los datos conservan muestras individuales, mínimos y máximos, tiempo de CPU,
tiempo del proceso completo, tamaño de fuentes, entorno y hashes del ejecutable
y de las fuentes. La medición del proceso completo incluye el worker y no se
etiqueta como tiempo de CLI.

En cada muestra se verifican los bytes mediante SHA-256 y las longitudes en bits
y bytes contra un resultado calculado por el generador. Un fallo interrumpe el
benchmark y queda registrado en el JSON. Las fuentes grandes son temporales;
solo se guardan los informes Markdown, CSV y JSON.

[Resultados en Windows](results/windows-2026-12-16.md),
[muestras JSON](results/windows-2026-12-16.json) y
[resumen CSV](results/windows-2026-12-16.csv).

## Texto frente a LMEM

Para repetir los mismos casos con los compiladores actuales y ambas formas de
cargar tablas:

```powershell
cmake --build Flatlang/build --target flatlang flatlang_bench --parallel
python -B Flatlang/benchmarks/compare_lmem.py --native Flatlang/build/flatlang_bench.exe --compiler Flatlang/build/flatlang.exe --cases 1x10000 1x100000 1x500000 10x100000 --queries 100000 --runs 5 --warmups 1 --output Flatlang/benchmarks/results/windows-text-lmem-2026-12-16.json
```

Este comparador reutiliza el generador y los workers del benchmark original.
Vuelve a medir texto y LMEM en C y FlatlangLite; no mezcla tiempos anteriores
con los actuales. Comprueba también que el hash de la salida esperada coincida
con el informe original cuando el caso y la cantidad de consultas coinciden.

Cada caso genera una fuente con las tablas originales y un paquete `.fmem`
que contiene todas esas tablas. Las reglas y el archivo CODE son los mismos.
La generación del paquete se hace una vez mediante la CLI C antes de medir;
se registra su tiempo de proceso como dato de preparación, separado de las
compilaciones. Ambos lectores usan exactamente el mismo paquete.

Las cuatro variantes se ejecutan secuencialmente en procesos nuevos, con un
calentamiento por variante y modo. El orden rota por repetición para repartir
las posiciones de ejecución. Se mantienen los modos de carga con CODE vacío
y compilación con 100.000 consultas, así como los contadores de tiempo y memoria
del benchmark original. Son 160 muestras medidas y 32 calentamientos con los
parámetros anteriores.

El tiempo de LMEM incluye la lectura y validación completa del formato actual.
Los paquetes contienen índices de las cuatro columnas; el lector valida todos.
En texto los índices son diferidos: ninguno durante la carga y solo la columna
consultada durante la compilación. Se mide ese comportamiento tal como está
implementado. El tamaño del paquete también queda registrado, porque incluye
los índices y puede superar al texto original.

[Informe texto/LMEM](results/windows-text-lmem-2026-12-16.md),
[muestras JSON](results/windows-text-lmem-2026-12-16.json) y
[resumen CSV](results/windows-text-lmem-2026-12-16.csv).
