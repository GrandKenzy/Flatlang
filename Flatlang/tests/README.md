# Validación de la implementación en C

Desde la raíz del repositorio, después de construir con CMake:

```powershell
ctest --test-dir Flatlang/build --output-on-failure
```

CTest registra siete grupos.

- `native`: pruebas escritas en C de buffers, alias, reemplazos, orden de bytes,
  enteros grandes, UTF-8, crecimiento de índices y propiedad de los resultados.
- `native_discovery`: construye una copia temporal, añade un `.c` con una función
  de nombre arbitrario y la expone desde el `.h`. Un build incremental debe
  reconocerla sin editar el motor ni CMake. También verifica cambios de solo header.
- `external_directives`: construye FlatLang junto con una extensión declarada por
  `DIRECTIVE "ruta/header.h" PREFIJO`. Verifica llamadas desde ORCH, rutas con
  espacios, errores de importación y funciones desconocidas, protección de las
  fuentes y descubrimiento de nuevos exports al recompilar.
- `directives`: pruebas del ejecutable y la API C para las directivas exclusivas
  de ORCH. Comprueban el momento de ejecución, la creación del archivo, los errores
  y la ausencia de bytes adicionales. No requieren implementar las directivas
  en la referencia Python, que permanece congelada.
- `parity`: ejecución de las pruebas de FlatlangLite y casos
  adicionales, utilizando la biblioteca compartida y el ejecutable en C.
- `mutable_tables` verifica `SET` en texto y FMEM V2, anchos, permisos por tabla,
  consultas tras escrituras, aislamiento de celdas y archivos malformados.
- `fmem_parity`: paquetes V1 creados por ambos escritores y cargados por ambos
  lectores, comparación exacta del archivo .fmem y del binario final, crecimiento
  de estructuras hasta 10.000 filas y rechazo de paquetes dañados.

`parity.py` conserva intactos los archivos de FlatlangLite. Intercepta cada
llamada a `compile_sources`, compila las mismas cuatro fuentes con ambas
implementaciones y compara los bytes, la longitud exacta en bits y la división
DATA/CODE. También contrasta el rechazo de fuentes inválidas y el mensaje y
las líneas de `FERROR`. Los tests originales que inspeccionan objetos internos
continúan verificando las estructuras de Python; los tests nativos cubren
las estructuras básicas de C. Las pruebas originales de CLI ejecutan el
binario en C en procesos separados.

Los casos adicionales incluyen programas aleatorios con `REPLACE`, enteros
en tres bases y anchos de hasta 1024 bits, caracteres Latin-1, tablas con
crecimiento de índices y filas duplicadas, gramática incompleta y 128
compilaciones concurrentes. La semilla es fija. Se compara también la carga
de proyectos en rutas Unicode, con LF/CRLF y manifiestos inválidos.

Para ver el recuento detallado en una compilación MinGW de Windows:

```powershell
python -B Flatlang/tests/parity.py --library Flatlang/build/libflatlang_api.dll --executable Flatlang/build/flatlang.exe
```

La validación incluye GCC en Release, Clang y una compilación Clang con
`-fsanitize=undefined -fsanitize-trap=all`. Las directivas también se verifican con
esa instrumentación.
AddressSanitizer no pudo configurarse en este equipo porque falta su runtime
para el destino GNU de Windows; no se presenta como una comprobación realizada.
El adaptador POSIX requiere validación en su plataforma.

La suite incluye 177 pruebas de FlatlangLite y 53 comprobaciones cruzadas
específicas de FMEM, además de las comparaciones generadas de fuentes y proyectos.
El log de CTest conserva los recuentos detallados. La prueba de referencia FMEM
produce 119 bits y los bytes A000341212344000A50000A5FFFFBE, comprobados contra
una salida independiente del escritor de paquetes.
