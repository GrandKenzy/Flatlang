# TAG

`TAG` asocia una etiqueta descriptiva a un espacio definido con `DEFINE SPACE`.

## Etiqueta explícita

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
TAG "str" TO SPACE nombre
```

`TAG "<etiqueta>" TO SPACE <nombre>` establece una etiqueta explícita. Si el compilador había inferido otra, prevalece la etiqueta explícita. La etiqueta es metadato del compilador: no ocupa bytes en el `SPACE`, no modifica el valor y no crea una instrucción de máquina.

## Etiquetas inferidas

Para evitar anotaciones repetitivas, el compilador asigna una etiqueta según el tipo de literal utilizado para inicializar el espacio:

| Literal usado en `SET SPACE` | Etiqueta inferida |
| --- | --- |
| Texto entre comillas, como `"Ken"` | `str` |
| Número entero | `number` |
| Número de punto flotante | `float` |

La inferencia describe el literal; no determina por sí sola el formato binario de un entero o de un flotante. Un `SPACE` declarado pero no inicializado ni etiquetado aún no tiene etiqueta inferida.

## Consultar la etiqueta

```text
TAG TO SPACE nombre
```

`TAG TO SPACE <nombre>` consulta la etiqueta conocida por el compilador. En el ejemplo anterior devuelve `str`, incluso si se omite `TAG "str" TO SPACE nombre`, porque el texto ya permite inferirla. Esta consulta es de compilación y no genera código ejecutable; su presentación concreta en la interfaz del compilador queda por definir.

Véanse [DEFINE](define.md) y [SET](set.md).
