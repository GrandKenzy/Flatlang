# Sintaxis de FlatLang

FlatLang permite nombrar el lugar donde vive cada dato. En este ejemplo, `contador` es memoria y `total` es un registro. La lectura y la escritura aparecen en líneas distintas.

```text
SECTION DATA
DEFINE SPACE W contador
SET SPACE 1 IN contador

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W

DEFINE POINT inicio
    LOAD SPACE contador IN REG total
    ADD 1 TO REG total
    STORE REG total IN SPACE contador
    GOP inicio
```

El ejemplo usa la **propuesta de contrato 1**. La palabra `WORK` identifica el uso del registro y `0` su posición dentro de ese grupo. El [mismo programa en dos perfiles](plan/ejemplos.md) muestra qué cambia al elegir otra arquitectura.

## Reglas de partida

[SECTION](section.md) · [DEFINE](define.md) · [PROPERTY](property.md) · [SET](set.md) · [TAG](tag.md) · [GOP](gop.md)

## Plan de sintaxis

El contrato 1 es un borrador. Describe cómo escribir declaraciones, operandos, instrucciones y bloques. El alcance se limita a la sintaxis.

| Para entender cómo se escribe… | Documento |
| --- | --- |
| La parte fija del lenguaje y lo que puede variar entre destinos | [Contrato](plan/contrato.md) |
| Una unidad completa, sus palabras, literales y secciones | [Gramática general](plan/gramatica.md) |
| Un espacio, una cadena, una serie de datos o una estructura con campos | [Datos y disposición en memoria](plan/datos.md) |
| Una constante, una tabla local o una consulta al perfil | [Tablas y configuración](plan/tablas.md) |
| Un registro por función o por ID, con su ancho | [Registros](plan/registros.md) |
| Un inmediato, una copia, una carga o una dirección | [Movimiento de datos](plan/movimiento.md) |
| Una operación entera, un desplazamiento o una comparación | [Operaciones](plan/operaciones.md) |
| Un punto, un salto, una secuencia y su interfaz | [Control y secuencias](plan/sequence.md) |
| Pila, flotantes, vectores, operaciones atómicas y operaciones propias del destino | [Capacidades y extensiones](plan/extensiones.md) |
| Un perfil con bloques y tablas de RIF | [Perfil RIF](plan/rif.md) |
| Programas completos y ejemplos de formas rechazadas | [Ejemplos](plan/ejemplos.md) |

Para empezar por el código, lee [la secuencia que suma cuatro muestras](plan/ejemplos.md#sumar-cuatro-muestras). Para diseñar un destino, empieza por [el contrato](plan/contrato.md).
