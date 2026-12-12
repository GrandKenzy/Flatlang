# TAG

`TAG` asocia una etiqueta descriptiva a un espacio definido con `DEFINE SPACE`.

## Etiqueta explícita

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
TAG "str" TO SPACE nombre
```

`TAG "<etiqueta>" TO SPACE <nombre>` establece una etiqueta explícita. Si el compilador había inferido otra, prevalece la etiqueta explícita. La etiqueta es un metadato del compilador y ocupa cero bytes en la reserva.

## Etiquetas inferidas

El literal de `WITH` o `SET SPACE` aporta la etiqueta inicial. Por ejemplo, `DEFINE SPACE saludo WITH "Ken"` establece `str`. Las [directivas de rendimiento](plan/rendimiento.md) van en la secuencia y tienen un alcance distinto.

| Literal del inicializador | Etiqueta inferida |
| --- | --- |
| Texto entre comillas, como `"Ken"` | `str` |
| Número entero | `number` |
| Número de punto flotante | `float` |

La inferencia describe el literal. El perfil determina el formato binario del dato. Un `SPACE` declarado pero no inicializado ni etiquetado aún no tiene etiqueta inferida.

## Consultar la etiqueta

```text
TAG TO SPACE nombre
```

`TAG TO SPACE <nombre>` consulta la etiqueta conocida por el compilador. En el ejemplo anterior devuelve `str`, incluso si se omite `TAG "str" TO SPACE nombre`, porque el texto ya permite inferirla. La consulta se realiza durante la compilación. La presentación del resultado pertenece a la herramienta.

## Relación con una firma externa

Una etiqueta informa sobre los datos. `TAG "str" TO SPACE nombre` conserva la misma reserva de memoria. En una [firma externa](plan/abi.md#formas-de-la-firma), un parámetro que recibe texto se declara por su forma de acceso, por ejemplo `ADDRESS TO LW FOR READ UNTIL ZERO`. La dirección se pasa explícitamente con `WITH ADDRESS OF SPACE nombre`.

Véanse [DEFINE](define.md), [SET](set.md) y [el índice](README.md).
