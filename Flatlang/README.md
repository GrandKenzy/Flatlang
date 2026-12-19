# FlatLang V1 en C

Implementación modular en C11 de FlatLang V1. Incluye compilador, CLI,
biblioteca estática y biblioteca compartida. Para ejecutar el compilador
se necesita únicamente su ejecutable y las bibliotecas del toolchain utilizado.
Python se usa como referencia durante las pruebas.

## Compilar y ejecutar

Desde la raíz del repositorio, con CMake, Ninja y GCC en `PATH`:

```powershell
cmake -S Flatlang -B Flatlang/build -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release
cmake --build Flatlang/build --parallel
.\Flatlang\build\flatlang.exe .\Flatlang\example\linker -o salida.bin
ctest --test-dir Flatlang/build --output-on-failure
```

CMake permite seleccionar otro compilador C11 o generador. Con un generador
de varias configuraciones, añade `--config Release` al compilar y `-C Release`
a CTest. La validación realizada en Windows utiliza GCC 16.1 y Clang 21.1
con destino MinGW. El adaptador POSIX está incluido, pero aún no se ha ejecutado
en Linux o macOS.

Para construir sin pruebas ni búsqueda de Python:

```powershell
cmake -S Flatlang -B Flatlang/build -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build Flatlang/build --parallel
```

La CLI acepta `flatlang [linker] [-o salida.bin]`. Sin linker busca
`example/linker` desde el directorio actual. Sin `-o` escribe `flang.bin`
junto al manifiesto. Los errores de compilación salen por `stderr` y devuelven
1. `FERROR` imprime el mensaje con `printf("Error: %s\n", mensaje)` en `stdout`
y devuelve 1. Los argumentos inválidos y el intento de sobrescribir una fuente
devuelven 2. Una compilación fallida no escribe el binario.

## Lenguaje conservado

El linker enumera cuatro archivos obligatorios, en este orden:

```text
DATA data.flang
CORE core.flang
ORCH orquestador.flang
CODE code.flang
```

Después admite entradas opcionales `DIRECTIVE "ruta/header.h" PREFIJO` para
extensiones C compiladas junto con el motor mediante `FL_PROJECT_LINKER`.
El ejemplo [RIF](../RIF/README.md) muestra cómo construirlas y llamarlas en ORCH.

Las rutas relativas se resuelven junto al manifiesto. Las fuentes son UTF-8;
los strings de DATA representan bytes Latin-1. La salida concatena las reservas
publicadas con `PUSH` y los bits emitidos por CODE. El último byte se completa
con ceros, conservando la longitud exacta en la API.

Se conservan las operaciones de V1: `DEFINE`, `EMISOR`, reservas y `PUSH`,
tablas, `RULE`, `POINT`, `SLOT` con alternativas, `IFSLOT` y sus ramas,
`IFSLOT IMM` con `?value`, `PUT` con `LE`/`BE`, `REPLACE`, `JUMP` y sus
condicionales, y `FERROR`. Los enteros se almacenan en bytes y usan anchos
naturales de 8/16/32/64/128… bits. Los valores mayores de 64 bits utilizan
arrays de bytes.

La [guía de sintaxis del prototipo](../FlatlangLite/core/README.md)
sigue siendo la especificación detallada de V1. Los textos de errores normales
pueden diferir entre implementaciones; se compara su aceptación o rechazo,
y además el mensaje y las ubicaciones de `FERROR`.

## Estructuras y módulos

El núcleo usa `struct`, enums, índices enteros, arrays contiguos y buffers
`uint8_t`. Cada compilación tiene su propio contexto y arena de memoria.
Los catálogos y las columnas consultadas de las tablas emplean índices hash
en memoria; las filas se almacenan en un array por filas. Los índices de
columnas se crean en la primera consulta. No hay dependencia de SQLite.

| Módulo | Responsabilidad |
| --- | --- |
| `memory.c`, `index.c` | Arena, vectores e índices de nombres |
| `source.c` | UTF-8, líneas, comentarios y tokens |
| `bits.c`, `numbers.c`, `values.c` | Bits exactos, enteros y valores |
| `core_parser.c`, `data_parser.c` | Definiciones, emisores, reservas y PUSH |
| `tables.c`, `orchestrator.c`, `program.c` | Tablas, bloques y compilación a instrucciones |
| `fmem_format.c`, `fmem_reader.c`, `fmem_writer.c`, `memory_loader.c` | Formato portable, paquetes y LMEM |
| `execution.c`, `compiler.c` | Ejecución iterativa y composición del binario |
| `platform.c`, `project.c`, `project_directives.c` | Archivos, rutas, manifiesto e importaciones |
| `directives.c`, `natdirs/`, `cmake/NativeDirectives.cmake` | Directivas y registro generado al compilar |
| `api.c`, `main.c` | API pública y CLI |

Los saltos y llamadas de SLOT se ejecutan con arrays explícitos de contextos y
continuaciones. La profundidad de los POINT no depende de la pila de llamadas
de C. Los ciclos de JUMP sin consumo se detectan durante la ejecución.

## API

El encabezado público es [include/flatlang.h](include/flatlang.h).
`flatlang_core` permite enlazar estáticamente y `flatlang_api` expone la misma
API mediante DLL o biblioteca compartida.

```c
#include "flatlang.h"

int main(void) {
    FlResult result = {0};
    int status = fl_compile_project("example/linker", &result);
    if (!status) status = fl_result_write(&result, "salida.bin");
    fl_result_free(&result);
    return status ? 1 : 0;
}
```

`fl_compile_sources` recibe cuatro `FlSource` en orden DATA, CORE, ORCH, CODE,
cada uno con puntero UTF-8 y longitud en bytes. Los textos solo deben seguir
vivos durante la llamada. `FlResult` expone los bytes, longitud total en bits,
bits de DATA y CODE, estado y diagnóstico. Los estados son 0 para éxito,
1 para error, 2 para `FERROR` y 3 para salida que coincide con una entrada.
La biblioteca devuelve `FERROR` al llamador; la CLI realiza la impresión.

Todos los punteros del resultado pertenecen a ese resultado. Hay que llamar
`fl_result_free` también tras un error y antes de reutilizarlo. No se deben
copiar sus recursos ni liberar campos por separado. Liberarlo dos veces es
seguro. Compilaciones con resultados separados pueden ejecutarse en paralelo.

La [guía de pruebas](tests/README.md) explica la comparación con FlatlangLite.

Las [directivas de compilación](DIRECTIVES.md) se procesan exclusivamente en
ORCH. La directiva nativa `#TEST` crea `test.bin` sin emitir código y no requiere
una declaración adicional en el linker. Estas extensiones se desarrollan en C.

Los [paquetes .fmem y LMEM](FMEM.md) permiten compilar tablas una vez y cargarlas
con sus índices preparados. El formato de solo lectura V1 se comparte con el
prototipo. En C, `@DTABLE` habilita FMEM V2 y `SET ?campo dato` permite
modificar la fila activa durante la compilación.

El [benchmark con tablas grandes](benchmarks/README.md) compara el tiempo de
compilación y el pico de memoria de C frente a FlatlangLite con proyectos idénticos.
