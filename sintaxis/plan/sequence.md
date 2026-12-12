# Puntos, saltos y secuencias

[Índice](../README.md) · [Notación](gramatica.md) · [Ejemplo completo](ejemplos.md#sumar-cuatro-muestras)

Una **secuencia** es un bloque de código con nombre. Su cabecera puede expresar [parámetros y resultados](fuente.md#firmas-de-valores) o los registros concretos que participan. Un **punto** identifica una posición dentro del cuerpo donde aparece. Esta distinción se ve tanto en la declaración como en el lugar de uso.

| Declaración | Forma de uso | Destino |
| --- | --- | --- |
| `DEFINE POINT vuelta` | `GOP vuelta` | Punto del mismo cuerpo |
| `DEFINE POINT listo` | `BRANCH TO POINT listo IF REG dato IS EQUAL TO 0` | Punto del mismo cuerpo si se cumple la condición |
| `DEFINE SEQUENCE sumar` con `TAKES` y `RETURNS` | `CALL sumar WITH muestras GIVING suma` | Secuencia por valores |
| `DEFINE SEQUENCE acumular` con `READS` y `UPDATES` | `CALL SEQUENCE acumular` | Secuencia por registros |
| Dentro de una secuencia | `RETURN FROM SEQUENCE` | Retorno de esa llamada |

## Una secuencia con entradas y salidas

```text
SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS muestra
PROPERTY muestra SIZE W
DEFINE REG FOR ROLE WORK 1 AS total
PROPERTY total SIZE W

ENTRY POINT inicio
DEFINE POINT inicio
    SET REG 0 IN total
    SET REG 12 IN muestra
    CALL SEQUENCE acumular
    SET REG 30 IN muestra
    CALL SEQUENCE acumular

DEFINE POINT espera
    GOP espera

DEFINE SEQUENCE acumular
    READS REG muestra
    UPDATES REG total
    ADD REG muestra TO REG total
    RETURN FROM SEQUENCE
END SEQUENCE
```

En esta forma de bajo nivel, el nombre de la secuencia aparece en las dos llamadas. Su cabecera dice qué registros forman la interfaz. El cuerpo principal y las secuencias usan los registros declarados al principio de `CODE`.

| Línea de interfaz | Qué comunica al lector |
| --- | --- |
| `READS REG muestra` | Entrada |
| `WRITES REG resultado` | Salida |
| `UPDATES REG total` | Entrada y salida en el mismo registro |
| `CLOBBERS REG temporal` | Registro temporal cuyo contenido puede cambiar |

Se escribe una línea por registro de la interfaz. Las secuencias sin parámetros pueden omitir la cabecera de registros. El borrador permite nombres de secuencia declarados más adelante y llamadas entre secuencias.

## Formas

```ebnf
punto = "DEFINE POINT" nombre fin
salto = "GOP" nombre | "BRANCH TO POINT" nombre "IF" condicion
llamada = "CALL SEQUENCE" nombre
secuencia = "DEFINE SEQUENCE" nombre fin
    [ firma_valores | interfaz { interfaz } ] { directiva } { local }
    linea { linea } "END SEQUENCE" fin
interfaz = ( "READS" | "WRITES" | "UPDATES" | "CLOBBERS" ) reg fin
importacion = "IMPORT SEQUENCE" nombre "FROM" texto fin { interfaz } "END IMPORT" fin
publicacion = "EXPORT SEQUENCE" nombre fin
```

`linea` incluye puntos, instrucciones, llamadas y bloques `IF` o `FOR EACH`. Una secuencia sin cabecera de valores ni registros puede llamarse con `CALL nombre` y vuelve con `RETURN FROM SEQUENCE`. Los [locales y parámetros](fuente.md) viven dentro de esa secuencia. Las [directivas](rendimiento.md) se escriben antes de los locales. La [condición](operaciones.md) de `BRANCH` se escribe completa. `GOP` conserva la regla [Go Point](../gop.md) y solo acepta un `POINT`. Los nombres de puntos son únicos en la unidad. Los saltos se mantienen dentro del cuerpo principal o dentro de una misma secuencia.

`RETURN FROM SEQUENCE` se admite dentro de una secuencia y puede aparecer en varios lugares. `END SEQUENCE` es el cierre textual del bloque. Las secuencias se declaran una a continuación de otra al final de `CODE`. Para expresar una repetición se emplean un punto y un salto, como en [la suma de muestras](ejemplos.md#sumar-cuatro-muestras).

## Interfaz entre unidades

```text
IMPORT SEQUENCE medir FROM "sensor"
    WRITES REG muestra
    CLOBBERS REG temporal
END IMPORT
EXPORT SEQUENCE acumular
```

En un proyecto, `EXPORT SEQUENCE` hace visible la firma a las demás fuentes declaradas con `SOURCE`. La [secuencia compartida](../../ejemplos/sumar.flang) se declara una sola vez. `IMPORT SEQUENCE` se reserva para describir una interfaz de registros procedente de una unidad externa al conjunto de fuentes del proyecto.

Estas declaraciones van después de las parejas `DEFINE REG` y `PROPERTY`, antes de los locales del cuerpo principal. `IMPORT` publica en la unidad local la firma que espera usar el programa. `EXPORT` identifica una secuencia definida en esa unidad. La llamada a esa secuencia se escribe `CALL SEQUENCE medir`. Para una firma portable, cada nombre local identifica el mismo rol, posición y ancho en ambas unidades. La elección de una convención de llamadas física corresponde al perfil.

Una [función externa](abi.md) tiene una firma de valores y una convención de llamada. `EXPORT FUNCTION` da un símbolo externo a una secuencia y vincula los parámetros y resultados con sus registros. [CALL SERVICE](sistemas.md) identifica una operación publicada por el sistema. `GOP` mantiene su único tipo de destino.
