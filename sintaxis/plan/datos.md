# Espacios, series y campos

[Índice](../README.md) · [Notación](gramatica.md) · [Regla original de SET](../set.md)

Una reserva declara cuánto cabe. El inicializador indica qué se coloca en ella. Un `TAG` permite describirla con palabras del programa.

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
TAG TO SPACE nombre

DEFINE SPACE LW estado
SET SPACE 1 IN estado
TAG "activo" TO SPACE estado
```

| Tamaño | Nombre | Bits | Bytes |
| --- | --- | ---: | ---: |
| `LW` | Little Word | 8 | 1 |
| `MW` | Middle Word | 16 | 2 |
| `W` | Word | 32 | 4 |
| `BW` | Big Word | 64 | 8 |
| `ADDRESS` | Dirección del perfil | `address_size` | Según perfil |

Cada espacio empieza en cero. En `nombre` caben exactamente los bytes UTF-8 `4B 65 6E` y el terminador `00`. Un `BW` inicializado con el mismo texto conserva cuatro ceros más después del terminador. El espacio debe alcanzar para el texto y el terminador juntos. `SET SPACE` pertenece a `DATA`. Para escribir durante la ejecución se usa [STORE](movimiento.md).

`TAG "activo" TO SPACE estado` fija la etiqueta explícita. `TAG TO SPACE nombre` es una consulta de compilación. En los inicializadores escalares, un texto sugiere `str`, un entero `number` y un decimal `float`. La etiqueta explícita prevalece. La etiqueta describe todo el espacio y su escritura es independiente del ancho.

## Reserva e inicialización en una línea

```text
SECTION DATA
DEFINE SPACE W contador WITH 7
DEFINE SPACE W datos WITH 3, 5, 8, 13
DEFINE SPACE mensaje WITH "Ken"
```

Un valor numérico crea un escalar del ancho escrito. Una lista de dos o más valores numéricos de la misma clase crea una serie del mismo ancho por elemento. El texto se admite como inicializador único. La cantidad se obtiene de la lista. Al omitir el tamaño solo se admite un literal de texto. En ese caso la reserva contiene tantos `LW` como bytes UTF-8 más el terminador. Por ejemplo, `"Ken"` ocupa cuatro y `"día"` ocupa cinco. El contenido de `mensaje` queda etiquetado como `str`.

Para reservar capacidad adicional se escribe `COUNT` y después un [SET SPACE](../set.md). Un espacio con `WITH` ya tiene inicializador. La unidad elige una sola forma de inicialización para cada parte del espacio. No se admite recortar valores, deducir un ancho numérico según el procesador ni agregar relleno entre elementos de una serie simple.

## Anchos con nombre

Para describir una medición de 12 bits se puede nombrar su ancho y el de los cuatro bits que identifican el canal. Las posiciones de los campos se cuentan desde el comienzo de la estructura y siguen el orden de bits del perfil.

```text
SECTION CONTRACT
USE CONTRACT 1
DEFINE WIDTH muestra12 AS 12 BITS
DEFINE WIDTH canal4 AS 4 BITS

SECTION DATA
DEFINE LAYOUT captura SIZE 2 BYTES
    FIELD canal SIZE canal4 AT OFFSET 0 BITS
    FIELD valor SIZE muestra12 AT OFFSET 4 BITS
END LAYOUT
DEFINE SPACE OF LAYOUT captura ultima
```

`DEFINE WIDTH` declara un tamaño fijo en bits en la cabecera. También se puede usar en `DEFINE SPACE`, `MEMORY`, `PROPERTY` y `LANES`. Usar un campo de 12 bits en una estructura requiere que el perfil admita esa disposición. Para nombrar una vista de registro de 12 bits se necesita además que el perfil publique esa vista. Los cuatro anchos incorporados mantienen sus tamaños.

## Series de datos

```text
SECTION DATA
DEFINE SPACE W muestras COUNT 4 ALIGN 4 BYTES
SET SPACE VALUES 3 5 8 13 IN muestras

DEFINE SPACE LW saludo COUNT 16
SET SPACE "Hola" IN saludo
```

`COUNT` cuenta elementos. `ALIGN` se expresa en bytes. Cada elemento ocupa el ancho declarado, o el tamaño completo de su `LAYOUT`. En `muestras` hay cuatro elementos de cuatro bytes. `AT INDEX 2` identifica el tercero, cuyo valor inicial es `8`. En `saludo` hay dieciséis bytes disponibles para la cadena con su terminador. Las listas `VALUES` agrupan dos o más valores numéricos del mismo ancho. La inicialización de un solo elemento usa `SET SPACE 8 IN muestras AT INDEX 2` como alternativa a la lista.

## Estructuras con posiciones explícitas

```text
SECTION DATA
DEFINE LAYOUT lectura SIZE 8 BYTES
    FIELD canal SIZE MW AT OFFSET 0 BYTES
    FIELD muestra SIZE W AT OFFSET 4 BYTES
END LAYOUT

DEFINE SPACE OF LAYOUT lectura bloque COUNT 2
SET SPACE 17 IN bloque AT INDEX 1 FIELD canal
```

En cada elemento, los bytes 2 y 3 quedan entre los dos campos. El tamaño total, la posición de cada campo y la unidad de medida están escritos en la declaración. El primer índice es cero. `bloque AT INDEX 1 FIELD canal` señala el campo `canal` de la segunda lectura.

## Formas

```ebnf
ancho_propio = "DEFINE WIDTH" nombre "AS" positivo "BITS" fin
espacio = "DEFINE SPACE" ( reserva | inicial_breve | cadena ) fin
reserva = ( tamano | "OF LAYOUT" nombre ) nombre
    [ "COUNT" positivo ] [ "ALIGN" positivo "BYTES" ]
inicial_breve = tamano nombre "WITH" dato { "," dato }
cadena = nombre "WITH" texto
inicial = "SET SPACE" ( dato | "VALUES" dato dato { dato } ) "IN" destino fin
destino = nombre [ "AT INDEX" natural ] [ "FIELD" nombre ]
etiqueta = "TAG" [ texto ] "TO SPACE" nombre fin
estructura = "DEFINE LAYOUT" nombre ( trazado | empaquetado ) "END LAYOUT" fin
trazado = "SIZE" positivo "BYTES" fin campo { campo }
campo = "FIELD" nombre "SIZE" tamano "AT OFFSET" natural ( "BITS" | "BYTES" ) fin
sitio = "SPACE" nombre [ "AT INDEX" indice ] [ "FIELD" nombre ]
indice = natural | variable
```

`dato` se define en [Tablas y configuración](tablas.md). `VALUES` se aplica a una serie simple desde su inicio. En `DATA` los índices son literales. En `CODE` también se admite `AT INDEX REG i`. En una transferencia escalar se nombra el elemento de la serie y, para una estructura, el campo. Para pedir la dirección de toda la reserva basta su nombre.

## Empaquetado opcional

`PACKED` permite describir un formato compacto sin calcular los desplazamientos de cada campo. La regla solo afecta a ese `LAYOUT`.

```text
SECTION DATA
DEFINE LAYOUT lectura PACKED MSB FIRST
    FIELD canal SIZE 4 BITS
    FIELD valor SIZE 12 BITS
END LAYOUT
DEFINE SPACE OF LAYOUT lectura muestra
SET SPACE 10 IN muestra FIELD canal
SET SPACE 291 IN muestra FIELD valor
```

```ebnf
empaquetado = "PACKED" ( "MSB" | "LSB" ) "FIRST" fin
    campo_compacto { campo_compacto }
campo_compacto = "FIELD" nombre "SIZE" ( ancho | positivo "BITS" ) fin
```

Los campos ocupan posiciones consecutivas en el orden de declaración. `MSB FIRST` toma primero el bit alto de cada campo y llena el byte del bit 7 al 0. `LSB FIRST` toma primero el bit bajo y llena el byte del 0 al 7. El siguiente byte sigue en la dirección de memoria siguiente. Los bits libres del último byte quedan en cero. Cada elemento de una serie de estructuras empieza en un byte nuevo.

| Orden explícito | `canal` | `valor` | Bytes en memoria |
| --- | --- | --- | --- |
| `MSB FIRST` | `0xA` | `0x123` | `A1 23` |
| `LSB FIRST` | `0xA` | `0x123` | `3A 12` |

El orden escrito prevalece dentro del formato, con independencia del orden nativo del procesador. Para una estructura con huecos o posiciones prescritas se usa la [forma con desplazamientos](datos.md#estructuras-con-posiciones-explícitas). Un programa que solo maneje números, textos o series puede prescindir de ambas formas.
