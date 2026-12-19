# Directivas de compilación

Las directivas comienzan con `#` como primer carácter después de los espacios
iniciales y solo se admiten en ORCH. Se procesan al leer ese archivo, conservando
el número de línea. No se almacenan en los programas de RULE/POINT y no emiten
bits ni instrucciones en CODE o en el binario final.

## Directiva nativa de prueba

```flang
#TEST
```

`#TEST` crea un archivo vacío llamado `test.bin` en el directorio de trabajo del
proceso. No requiere registrar ninguna extensión en el linker. La API C también
permite usarla al compilar fuentes en memoria sin un archivo linker.

Si el archivo existe, conserva su contenido. Repetir `#TEST` no añade bytes.
Si no se puede crear o abrir, la compilación falla con la ubicación de ORCH.
No admite argumentos; las directivas desconocidas también son errores.

Se permiten indentación y comentarios con punto y coma:

```flang
    #TEST ; Ejecutada durante la lectura de ORCH
```

Una directiva puede aparecer entre declaraciones, dentro de una tabla o dentro
del texto de una RULE/POINT. Se retira antes de que esos elementos la interpreten
y no termina el bloque actual. Se ejecuta incluso si la regla o el punto no se
invocan, o si aparece en una rama que CODE no toma: las condiciones de slots son
lógica del programa de reglas, no condiciones del procesamiento de directivas.

El efecto ocurre al alcanzar la línea durante la compilación. Si posteriormente
falla CODE, el archivo ya creado permanece. El directorio base de LMEM no cambia
la ubicación de `test.bin`.

`#` dentro de strings, mensajes, rutas o comentarios conserva su significado
literal. Los otros archivos del proyecto rechazan las líneas de directivas.
El generador de paquetes FMEM admite solo tablas y rechaza directivas sin
ejecutarlas.

Las directivas nativas viven en `natdirs/`. `natdirs/main.h` expone la función
`TEST`, cuya implementación está en `natdirs/test.c`. El contexto de compilación
se pasa de forma implícita; la llamada del lenguaje sigue siendo `#TEST` sin
argumentos, prefijo ni registro en el linker.

`src/directives.c` reconoce las llamadas y despacha mediante un registro generado
desde las declaraciones de `natdirs/main.h`; el motor no contiene nombres de
directivas nativas. CMake compila automáticamente los archivos `natdirs/*.c`.
Las pruebas en
`tests/directives.py` verifican exclusivamente el ejecutable y la API C;
FlatlangLite permanece congelado.

## Añadir otra nativa

1. Crear su implementación en un archivo `.c` de `natdirs/`, o añadir la función
   a uno de los archivos existentes de esa carpeta.
2. Declararla en `natdirs/main.h` con la firma `void NOMBRE(FlContext *context);`.
   También se admite omitir el nombre del parámetro en la declaración.
3. Recompilar normalmente con `cmake --build Flatlang/build --parallel`.

No se edita el motor, una lista manual de exports ni CMake para cada nueva
directiva. El build detecta tanto archivos `.c` nuevos como cambios del encabezado
y regenera `build/generated/native_registry.h`. Este archivo es generado y no
debe editarse. El encabezado utiliza declaraciones simples con `FlContext *`
como primer parámetro y los argumentos posicionales descritos más abajo.

`TEST2` está implementada en `natdirs/test2.c` y expuesta en el mismo encabezado:

```flang
#TEST2
```

Crea `test2.bin` con las mismas reglas de `TEST`: ejecución durante la compilación,
archivo vacío si no existe y conservación del contenido si ya existe. No exige
prefijo ni entrada del linker y no emite código.

La prueba `native_discovery` añade una función con nombre arbitrario en una copia
temporal, recompila y la invoca sin tocar el motor ni la lista de fuentes.
También comprueba que basta exponer una función existente editando solo el `.h`.

## Directivas externas con prefijo

Después de DATA, CORE, ORCH y CODE, el linker admite entradas opcionales:

```text
DIRECTIVE "../RIF/directives/rifdir.h" RIF
```

La ruta entre comillas se resuelve respecto al linker y puede contener espacios.
El prefijo es obligatorio y debe ser un identificador; no puede repetirse ni
coincidir con el nombre de una directiva nativa. Se pueden registrar varios
encabezados, cada uno con su prefijo.

El encabezado expone funciones con la misma firma de las nativas:

```c
typedef struct FlContext FlContext;
void hello(FlContext *context);
```

En ORCH se invocan por prefijo y nombre:

```flang
#RIF hello
```

El contexto C es implícito. `hello` no declara argumentos adicionales.
Una función desconocida, no expuesta o llamada sin su prefijo es un error.

Para construir el motor junto con las implementaciones declaradas en un linker,
se configura CMake con `-DFL_PROJECT_LINKER=/ruta/absoluta/al/linker`. CMake lee
los encabezados declarados y compila todos los `.c` ubicados junto a cada uno.
El ejecutable y la biblioteca de API resultantes incorporan esas funciones
directamente; no hay carga posterior de DLL ni compilación de código en runtime.
El ejemplo completo y los comandos están en `../RIF/README.md`.

Cada proyecto debe importar explícitamente su encabezado y prefijo mediante
`DIRECTIVE`, aunque la función esté incorporada en ese motor. Si la pareja no
corresponde a lo compilado, la compilación del proyecto falla. Las fuentes en
memoria sin linker siguen admitiendo las nativas; no activan extensiones.

Tras añadir un `.c` o una declaración al encabezado, basta recompilar normalmente.
CMake detecta los cambios y regenera el registro sin editar el motor. Cambiar las
entradas del linker configurado también reconstruye ese registro. Para usar otro
linker se vuelve a configurar `FL_PROJECT_LINKER`.

Los encabezados y fuentes de las extensiones quedan protegidos contra su uso
accidental como ruta de salida del compilador. La prueba `external_directives`
construye una extensión temporal y verifica la ejecución, el prefijo, los errores,
el binario generado y el descubrimiento de otra función con una recompilación.

## Funciones con argumentos y estado

El registro reconoce prototipos `void` que reciben primero `FlContext *`.
Los siguientes parámetros se declaran en el orden de la llamada. Se admiten
`size_t` para enteros decimales sin signo y `const char *` para texto UTF-8
entre comillas dobles. Esta interfaz se aplica a nativas y externas.

```c
#include "flatlang_directives.h"
void SETSTACK(FlContext *context, size_t capacity);
```

```flang
#RIF SETSTACK 60
```

CMake genera una llamada C con los tipos de cada declaración. El motor valida
todos los argumentos antes de invocarla. Rechaza cantidades incorrectas,
desbordamientos de `size_t`, signos, tipos incompatibles y strings sin cierre.
Los strings admiten espacios, punto y coma y los escapes `\"`, `\\`, `\n`,
`\r` y `\t`. Las funciones sin argumentos continúan rechazando valores extra.

Para añadir una función basta con exponer el prototipo en el encabezado
importado, escribir su implementación en la misma carpeta y recompilar.
El generador lee esos prototipos directamente. No expande macros ni sigue
otros encabezados para buscar funciones.

La interfaz C de [flatlang_directives.h](include/flatlang_directives.h)
permite mantener estado dentro de la compilación sin añadir campos al motor.

- `fl_directive_state(c, &clave, sizeof(Estado))` devuelve almacenamiento
  inicializado a cero en el primer acceso. Usa la dirección de una variable
  estática distinta para cada tipo de estado. Reutiliza la misma clave y tamaño
  en las llamadas que lo comparten.
- `fl_directive_array(c, cantidad, tamaño)` comprueba el tamaño y reserva
  elementos inicializados a cero. El motor libera ambas reservas con el
  resultado de la compilación, también en caso de error.
- `fl_directive_error(c, mensaje)` interrumpe la compilación con un diagnóstico
  en la línea de ORCH.
