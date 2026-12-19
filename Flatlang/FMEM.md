# Paquetes de tablas y LMEM

Un archivo `.fmem` contiene tablas listas para consultar durante la compilación.
El generador C admite bloques `@TABLE` y `@DTABLE` completos y comentarios.
Puede unir varias fuentes, en el orden de sus argumentos. Rechaza reglas,
puntos, `LMEM` y otras instrucciones; no ejecuta lógica de ORCH ni CODE.

Desde la raíz del repositorio, después de compilar C:

```powershell
.\Flatlang\build\flatlang.exe --build-mem Flatlang/example/memory/tablas.flang -o Flatlang/example/memory/registros.fmem
.\Flatlang\build\flatlang.exe Flatlang/example/memory/linker -o Flatlang/example/memory/salida.bin
```

Las mismas operaciones en FlatlangLite:

```powershell
python -B FlatlangLite/main.py --build-mem Flatlang/example/memory/tablas.flang -o Flatlang/example/memory/registros.fmem
python -B FlatlangLite/main.py Flatlang/example/memory/linker -o Flatlang/example/memory/salida.bin
```

El ejemplo produce los bytes `A5 5A`. Para unir varias fuentes:

```text
flatlang --build-mem registros.flang instrucciones.flang -o arquitectura.fmem
```

`-o` es obligatorio al generar paquetes. Cada fuente debe cerrar sus tablas;
una tabla no puede comenzar en un archivo y terminar en otro. Una fuente vacía
es válida y puede producir un paquete vacío de 64 bytes. El archivo de salida
debe ser distinto de todas las fuentes.

## Uso desde ORCH

```flang
LMEM "memorias/registros.fmem"
LMEM "memorias/instrucciones.fmem"

RULE emitir:
    IFSLOT $Registros.nombre
        PUT ?bits
    ENDIFSLOT
```

Cada `LMEM` carga todas las tablas del paquete en el catálogo de ORCH. Puede
combinarse con tablas de texto. Como `@TABLE`, comienza una declaración global
y termina el bloque RULE/POINT anterior. Las reglas pueden referirse a tablas
cargadas más abajo. Dentro de una tabla abierta se esperan filas o `@END`.

Las rutas relativas parten del directorio del archivo ORCH, incluso si el
linker y el directorio de trabajo son distintos. Se admiten espacios, punto y
coma y rutas Unicode. Usa `/` como separador, o escribe `\\` para representar
una barra inversa. Las comillas interiores se escriben `\"`. No se admiten
rutas vacías, NUL ni escapes adicionales.

Los nombres de tablas y columnas conservan su significado. Los nombres de
tabla repetidos, incluso al cargar el mismo paquete dos veces, son errores.
Se conserva el orden de las filas y la primera coincidencia de una clave
duplicada. Las comparaciones mantienen el texto exacto: `0x01` y `00000001`
siguen siendo claves distintas aunque representen los mismos bits.

Los campos binarios conservan su ancho exacto, incluidos ceros iniciales y
anchos que no completan un byte. `PUT`, `REPLACE`, LE/BE y los condicionales
consultan las tablas cargadas con la misma sintaxis. Un campo que contiene una
palabra sigue siendo una palabra; no se resuelve automáticamente contra CORE.

El paquete es memoria de compilación. `LMEM` registra sus tablas; los bytes del
binario final siguen procediendo de PUSH y de las reglas invocadas por CODE.
Los paquetes cargados se registran como dependencias y quedan protegidos frente
a una salida que intente sobrescribirlos. Un paquete inválido impide compilar y
no modifica una salida previa.

## Tablas mutables en C

`@TABLE` conserva la semántica de solo lectura de V1. El escritor elige V2 si
hay al menos una `@DTABLE`. Un mismo paquete puede contener ambos tipos y `LMEM`
lee las dos versiones. FlatlangLite permanece en V1.

```flang
@DTABLE Estado
| nombre  | id       |
| default | 00000000 |
@END

RULE Cambiar:
    IFSLOT $Estado.nombre
        SET ?id 1
        PUT ?id
    ENDIFSLOT
```

En CODE, `Cambiar default` escribe un uno en la celda de ocho bits y emite
`01` hexadecimal mediante `PUT`. `SET` por sí solo no emite bits.

* `SET ?destino dato` escribe en la fila activa de `IFSLOT`, `ELIFSLOT`,
  `JUMPIF` o `JUMPELIF`. El contexto activo debe ser una fila de `@DTABLE`.
* Se admiten literales de bits o hexadecimales, etiquetas de CORE o DATA y
  `?otroCampo` de la misma fila. La celda de destino debe ser binaria o
  hexadecimal. Las palabras son de solo lectura.
* El ancho inicial de cada celda es fijo. Un valor corto se completa con
  ceros a la izquierda. Un valor más ancho falla incluso si comienza con ceros.
  Para búsquedas posteriores se conserva la base del destino y su ancho.
  En hexadecimal se usa el prefijo `0x` y dígitos `A` a `F` en mayúsculas.
* Los cambios se ven en las operaciones siguientes de la misma compilación,
  incluidas las lecturas de `PUT` y `REPLACE`. El archivo original se conserva.
  Una nueva compilación parte de los valores iniciales.
* La primera escritura en una columna crea un array de punteros a filas.
  Solo se reservan texto y bits privados para cada celda modificada. Las
  consultas de las demás columnas mantienen sus índices. El índice de la
  columna editada se reconstruye al buscar en ella, reutilizando sus buckets
  y conservando la primera coincidencia en caso de claves repetidas.

## API y almacenamiento

C expone `fl_build_memory(paths, count, &result)`. Los bytes de `FlResult`
contienen el paquete y se escriben con `fl_result_write`, con las mismas reglas
de propiedad y liberación que una compilación normal. `fl_compile_sources_at`
acepta un directorio base explícito para LMEM. `fl_compile_sources` usa el
directorio actual; `fl_compile_project` usa el origen real de ORCH.

Python expone `core.build_memory(paths) -> bytes`. `compile_sources` acepta
`base_dir=...` y una lista opcional `dependencies=...` que recibe las rutas
de los paquetes cargados. `main.link_project` configura ambos automáticamente.

Cada lector valida el archivo completo antes de ejecutar CODE. Comprueba
cabecera, versión, límites, referencias, cadenas, payloads, relleno e índices,
incluida la primera fila de las claves duplicadas. C lee el archivo en una
asignación exacta y conserva vistas sobre el bloque; Python conserva un bloque
inmutable y vistas de tablas. Los lectores utilizan los índices preparados y
los bits empaquetados, sin reconstruir arrays de filas ni índices de búsqueda.
Esta versión usa lectura de archivo; no implementa todavía mapeo de memoria.

Los módulos de formato, lector, escritor y carga de LMEM están separados en
ambas implementaciones. El formato común se documenta en
[fmem-format.md](fmem-format.md).
