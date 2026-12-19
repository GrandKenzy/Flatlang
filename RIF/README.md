# RIF

RIF lee bloques nombrados de un archivo `.rif`, los convierte en tablas de
FlatLang y utiliza su API C `fl_build_memory()` para generar un paquete FMEM.
La sintaxis de bloques pertenece exclusivamente a RIF; FlatLang recibe tablas
normales. El motor y el formato FMEM no se duplican.

```powershell
cmake -S RIF -B RIF/build -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release
cmake --build RIF/build --parallel
.\RIF\build\rif.exe "RIF/example/config.rif"
ctest --test-dir RIF/build --output-on-failure
```

Una compilación correcta sigue imprimiendo `Hello`. Los errores devuelven 1.
Para construir sin pruebas ni buscar Python, añade `-DBUILD_TESTING=OFF`.

## Bloques

```rif
@block config:
    enabled 00000001
    mode fast
@blockend

@block opcodes:
    nop 0x90
    ret 0xC3
@blockend
```

Cada bloque produce una tabla con su mismo nombre y dos columnas fijas:
`dato` y `valor`. Todas las líneas interiores son datos, incluida una línea
literal `dato valor`. Se conserva el orden de bloques y filas.

Los nombres son identificadores ASCII y distinguen mayúsculas: comienzan por
letra o `_` y continúan con letras, dígitos o `_`. No se admiten bloques
anidados ni nombres repetidos. Cada fila contiene exactamente dos campos
separados por espacios o tabuladores. Se permiten bloques vacíos, líneas vacías,
archivos vacíos, UTF-8 con BOM opcional y terminaciones LF/CRLF/CR.

FlatLang valida los campos con sus reglas de tablas existentes: palabras sin
comillas, bits exactos y hexadecimales. No se añaden strings, enteros decimales
ni flotantes. Las claves repetidas conservan la regla de FlatLang de utilizar
la primera coincidencia al consultar una columna.

## Archivos generados

Cada ejecución correcta deja `rif_flang_build_temp` en el directorio de trabajo
actual con estos archivos:

| Archivo | Contenido |
| --- | --- |
| `data.flang`, `core.flang`, `code.flang` | Vacíos por ahora |
| `tablas.flang` | Una `@TABLE` por bloque y la `@DTABLE Sintaxis` |
| `bloques.fmem` | Paquete V2 con las tablas de los bloques y el ID de sintaxis |
| `orchestator.flang` | `LMEM "bloques.fmem"` |
| `linker` | DATA, CORE, ORCH y CODE, seguidos de la importación de directivas RIF |

El linker añade `DIRECTIVE "/ruta/absoluta/a/RIF/directives/rifdir.h" RIF`.
La construcción CMake configura esa ruta al encabezado de RIF utilizado por el
motor, así que ejecutar desde otro directorio no cambia la importación.

Los archivos de texto generados se reinicializan. Si FlatLang rechaza las tablas,
no se activa el `LMEM` en ORCH ni se sustituye un paquete anterior válido.
La entrada está protegida contra su uso como archivo generado, también cuando
dos rutas son enlaces al mismo archivo.
La carpeta se conserva al terminar. Esta etapa genera el paquete y el proyecto
intermedio; todavía no ejecuta CODE ni produce un programa final.

| Módulo | Responsabilidad |
| --- | --- |
| `main.c` | Coordina lectura, traducción y generación |
| `blocks.c` | Reconoce exclusivamente la sintaxis de bloques de RIF |
| `buffer.c`, `file_io.c` | Buffers contiguos y entrada/salida UTF-8 |
| `build_files.c`, `paths.c` | Proyecto intermedio, linker y rutas |
| `memory_build.c` | Llama a la API pública de FlatLang y libera su resultado |

Las pruebas de `tests/blocks.py` comparan los paquetes byte a byte con tablas
FlatLang escritas de forma independiente, consultan sus datos mediante `LMEM`,
comprueban tablas de 10.000 filas, líneas largas, rutas Unicode y errores.
CMake también incluye las pruebas del motor C. FlatlangLite permanece congelado.

## ID de sintaxis

RIF añade esta tabla mutable al final del paquete, incluso si el archivo
de entrada está vacío. El nombre `Sintaxis` queda reservado.

```flang
@DTABLE Sintaxis
| nombre  | id       |
| default | 00000000 |
@END
```

En el ORCH generado se puede añadir una regla después de `LMEM "bloques.fmem"`.

```flang
RULE Elegir:
    IFSLOT $Sintaxis.nombre
        SET ?id 1
        PUT ?id
    ENDIFSLOT
```

`Elegir default` en CODE emite el byte `01`. El cambio de ID vive durante
esa compilación. Los bloques aportados por el usuario siguen siendo de solo
lectura. La sintaxis `@block` se mantiene exclusiva de RIF.

## Directivas C

Esta carpeta reemplaza la copia anterior del motor: las mejoras del motor se
hacen solamente en `Flatlang/`.

`directives/rifdir.h` expone `hello`, implementada en `directives/hello.c`.
`directives/dirrif.h` conserva también el nombre alternativo solicitado.
La función imprime `Hola, soy RIF` durante la compilación.

El proyecto de prueba está en `example/`. Su linker conserva los cuatro archivos
obligatorios y añade:

```text
DIRECTIVE "../directives/rifdir.h" RIF
```

En `example/orquestador.flang` se llama con:

```flang
#RIF SETSTACK 60
#RIF hello
```

`SETSTACK` reserva una pila vacía de hasta 60 elementos `size_t` en este ejemplo.
La capacidad es un entero decimal positivo. Una segunda declaración en la misma
compilación produce un error. La pila pertenece al contexto actual, se libera
con él y no emite bytes. Todavía no hay operaciones sobre sus elementos.
Esta directiva se invoca explícitamente en ORCH. El archivo `.rif` conserva
su gramática de bloques.

Las nuevas directivas pueden usar los argumentos y las reservas de memoria
descritos en la [interfaz de directivas de FlatLang](../Flatlang/DIRECTIVES.md).

Desde la raíz del repositorio, en PowerShell:

```powershell
cmake -S Flatlang -B Flatlang/build-rif -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release "-DFL_PROJECT_LINKER=$PWD/RIF/example/linker"
cmake --build Flatlang/build-rif --parallel
.\Flatlang\build-rif\flatlang.exe RIF/example/linker -o Flatlang/build-rif/hello.bin
```

El ejecutable incorpora las funciones durante su construcción; no carga código C
ni bibliotecas externas al ejecutar el compilador. Las rutas de `DIRECTIVE` son
relativas al linker. Añadir funciones requiere declararlas en el `.h`, incluir su
implementación entre los `.c` de esa carpeta y recompilar. El registro se genera
automáticamente.

El ejemplo imprime el saludo y genera `hello.bin` vacío porque CODE está vacío.
Las directivas solo se admiten en ORCH y nunca se insertan en el binario generado.
