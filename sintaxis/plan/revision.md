# Guía de revisión del contrato 1

[Índice](../README.md) · [Gramática](gramatica.md) · [Ejemplos](ejemplos.md)

La guía se puede usar con una fuente escrita en papel. Permite localizar la regla que decide cada caso antes de preparar una implementación. Los ejemplos describen la forma esperada de una unidad. No son resultados de ejecución.

## Qué ficha consultar

| Cuando una línea empieza por… | Revisar |
| --- | --- |
| `PHASE`, `IMPORT ARCHITECTURE`, `IMPORT SYSTEM`, `EXPOSE`, `SOURCE` | [Configuración del proyecto](fases.md) |
| `IMPORT RIF`, `BIND FORM` | [Enlaces de arquitectura](enlaces.md) |
| `LOCAL`, `TAKES`, `RETURNS`, `CALL nombre`, `FOR EACH`, `IF` | [Fuente y firmas de valores](fuente.md) |
| `REQUIRE NO`, `PREFER INLINE` | [Restricciones de coste](rendimiento.md) |
| `SECTION`, `USE CONTRACT`, `ENTRY POINT` | [Orden de la unidad](gramatica.md#secciones-y-orden) |
| `REQUIRE FEATURE`, `REQUIRE EXTENSION`, `INVOKE` | [Capacidades y extensiones](extensiones.md) |
| `USE TABLE`, `USE CONFIG`, `DEFINE CONSTANT`, `DEFINE TABLE` | [Metadatos](tablas.md) |
| `DEFINE WIDTH`, `DEFINE SPACE`, `DEFINE LAYOUT`, `SET SPACE`, `TAG` | [Datos](datos.md) |
| `DEFINE REG`, `PROPERTY` | [Vistas y anchos](registros.md) |
| `LOAD`, `STORE`, `SET REG`, `COPY`, `ZERO EXTEND`, `SIGN EXTEND`, `TRUNCATE` | [Movimiento](movimiento.md) |
| `ADD`, `DIVIDE`, `SHIFT`, `EXTRACT`, `TEST IF` y otras operaciones escalares | [Operaciones](operaciones.md) |
| `DEFINE POINT`, `GOP`, `BRANCH`, `DEFINE SEQUENCE`, `CALL SEQUENCE`, `RETURN` | [Control](sequence.md) |
| `IMPORT SEQUENCE`, `EXPORT SEQUENCE` | [Interfaz entre unidades FlatLang](sequence.md#interfaz-entre-unidades) |
| `USE ABI`, `IMPORT FUNCTION`, `EXPORT FUNCTION`, `CALL FUNCTION` | [Funciones](abi.md) |
| `USE SYSTEM`, `IMPORT SERVICE`, `CALL SERVICE` | [Sistema](sistemas.md) |
| `@block`, `@TABLE` en la descripción del destino | [RIF](rif.md), [interfaces](perfil-interfaces.md) y [transporte](transporte.md) |

## Distinguir las clases de error

| Información disponible | Caso | Lectura esperada |
| --- | --- | --- |
| Solo la línea | `SET "Ken" IN nombre` | Falta `SPACE` después de `SET`. |
| Estructura de la unidad | `IMPORT SERVICE` después de `ENTRY POINT` | La importación pertenece a la zona de vínculos, antes de la entrada. |
| Estructura del bloque | `CALL FUNCTION imprimir` seguido de `END IMPORT` | El cierre correspondiente es `END CALL`. |
| Clase del nombre | `GOP acumular` con `acumular` declarado como secuencia | Se usa `CALL SEQUENCE acumular`. |
| Tamaño conocido | `SET SPACE "Ken" IN nombre` con `nombre` de un solo `MW` | Los cuatro bytes requeridos exceden los dos reservados. |
| Vista del perfil | `PROPERTY RAX SIZE W` para una vista de 64 bits | El ancho requerido por `RAX` es `BW`. |
| Firma | `WITH CONTENT OF SPACE saludo` para el puntero de `puts` | Se espera `WITH ADDRESS OF SPACE saludo`. |
| Firma | Una sola salida para dos resultados | Añadir otro destino o `DISCARD RESULT` en la posición correspondiente. |
| Firma | `UNTIL ZERO` junto a `COUNTED BY cantidad` en un parámetro | El parámetro usa un único criterio de longitud. |
| Perfil | Se omite `USE ABI` y hay una ABI predeterminada compatible | La importación de la función puede usar esa convención. |
| Perfil | Falta la convención solicitada con `USING ABI` | La selección expresa una dependencia que el destino debe satisfacer. |
| Perfil | `USE SYSTEM "linux"` y llamada a un servicio ausente | El sistema seleccionado debe publicar la clave del servicio. |
| Transporte | Un `RESULT` de 64 bits repartido en dos partes de 32 | La llamada declara una salida de 64 bits. |
| Transporte | Dos resultados de 32 bits con un solo destino de 64 | La llamada requiere dos posiciones de salida, incluso si suma el mismo número de bits. |

## Casos de portabilidad

| Caso | Lectura esperada |
| --- | --- |
| El archivo raíz declara dos arquitecturas | Se elige una por proyecto. Las fuentes pueden figurar en varios proyectos. |
| El perfil contiene servicios y falta `IMPORT SYSTEM` en el proyecto | Los alias de servicios quedan fuera del ámbito del proyecto. |
| Una declaración local repite un alias publicado con `EXPOSE` | Conflicto de nombres. |
| `CALL sumar WITH muestras GIVING suma` y la serie es `MW` | Se esperaba una serie `W`. El ancho es parte de la firma. |
| `ADD 1 TO contador` con `contador` en memoria | Usar un local con `LOAD` y `STORE` para hacer visibles ambos accesos. |
| `PREFER INLINE` con una llamada que se conserva | La preferencia permite ese resultado. |
| `REQUIRE NO SPILLS` y el perfil necesita guardar un temporal por falta de registros | No se cumple la garantía solicitada. |
| `PACKED MSB FIRST` con dos campos de 4 y 12 bits | Para `0xA` y `0x123` se esperan los bytes `A1 23`. |

## Recorrido de una firma

En [la escritura de tres bytes](sistemas.md#escribir-tres-bytes-en-linux), el nombre `escribir` identifica la clave `"write"`. La [tabla de servicios](perfil-interfaces.md#selección-de-convenciones-y-firmas) asocia esa clave con `linux_write` en el perfil de ejemplo.

| Posición | Fuente | Contrato de la firma | Vista del ejemplo |
| --- | --- | --- | --- |
| Entrada 0 | `WITH VALUE 1` | `UNSIGNED W` | `W0` |
| Entrada 1 | `WITH ADDRESS OF SPACE mensaje` | Dirección de bytes para lectura | `X1` |
| Entrada 2 | `WITH VALUE 3` | `UNSIGNED BW` | `X2` |
| Salida 0 | `GIVING REG escritos` | `SIGNED BW` | `X0` |

Las posiciones empiezan en cero. El selector está en los metadatos. El cero de la cadena está en la memoria. Ninguno de los dos añade una línea `WITH`.

## Frontera de la propuesta

El contrato describe las formas escritas y los datos necesarios para interpretarlas. Quedan a cargo de cada implementación la generación de instrucciones, la selección de ubicaciones, el enlace, el arranque y la presentación de diagnósticos. Una unidad bien escrita puede requerir capacidades ausentes en un destino. Para distinguir esa situación de una errata, los ejemplos de esta guía identifican qué información hace falta en cada caso.
