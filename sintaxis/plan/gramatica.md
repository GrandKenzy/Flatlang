# Cómo se escribe una unidad

[Índice](../README.md) · [Contrato](contrato.md)

El punto de entrada es [`archivo`](fases.md#formas-de-los-archivos). Una fuente de programa usa `unidad` y empieza por `SECTION`. Un descriptor de proyecto, arquitectura o sistema empieza por `PHASE`. Una aplicación puede compartir un conjunto de descriptores entre muchas unidades.

Cada línea contiene una declaración, una instrucción o una parte de un bloque. Los espacios al principio de línea ayudan a leer el programa. Los bloques con nombre terminan con `END` y la clase de bloque.

```text
SECTION CONTRACT
USE CONTRACT 1

SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre      ; incluye el cero final

SECTION CODE
DEFINE POINT espera
    GOP espera
```

## Notación de las fichas

Las fichas forman una sola gramática descriptiva. El texto entre comillas dobles se escribe literalmente. Dentro de una frase como `"DEFINE SPACE"` las palabras se separan con uno o más espacios o tabuladores. Los nombres en minúsculas remiten a otras producciones. Los signos de notación se usan así.

| Notación | Lectura |
| --- | --- |
| `a b` | Primero `a`, después `b` |
| `a \| b` | Una de las dos formas |
| `[ a ]` | Parte opcional |
| `{ a }` | Cero o más repeticiones |
| `( a )` | Grupo |
| `fin` | Final de línea o final del archivo en la última línea |

Una línea con sangría dentro de la gramática continúa la producción anterior. Las producciones de una instrucción simple omiten `fin` cuando ya lo aporta su contenedor. Las líneas de ejemplo que ilustran una forma aislada pueden omitir las secciones o las declaraciones de contexto.

## Escritura y literales

- La fuente se escribe en UTF-8. Se aceptan finales de línea LF y CRLF. Las líneas en blanco y los comentarios se pueden intercalar entre líneas de cualquier bloque.
- Fuera de una cadena, `;` inicia un comentario hasta el final de la línea. Dentro de `"a;b"` es parte del texto.
- Las palabras fijas se escriben en mayúsculas. Una coma fuera de comillas separa los elementos de una lista y admite espacios a ambos lados. El separador decimal es el punto. Un `nombre` distingue mayúsculas de minúsculas. Empieza por una letra de `A` a `Z`, de `a` a `z` o por `_`. Después admite también dígitos. Se reservan las palabras exactas de la gramática. `total` y `Total` son distintos.
- Los nombres de anchos, datos, constantes, tablas, registros, puntos y secuencias son únicos en la unidad. Los campos y las columnas se nombran dentro de su estructura o tabla. Los alias locales de funciones y servicios siguen la misma regla de unicidad. Los nombres de parámetros y resultados son locales a cada firma. Un `LOCAL` pertenece a su cuerpo y el elemento de `FOR EACH` a su bloque. Se pueden repetir nombres en cuerpos independientes. Un nombre interior debe distinguirse de los nombres visibles que lo rodean. Los nombres externos se citan como texto.
- Cada entero decimal lleva dígitos contiguos. `0x` introduce hexadecimal y `0b` introduce binario. Se admite un signo menos inicial unido al número. Un decimal de punto flotante lleva dígitos a ambos lados del punto. Las cadenas usan comillas dobles, ocupan una línea y admiten `\"`, `\\`, `\n`, `\r` y `\t`.

| Terminal léxico | Ejemplos |
| --- | --- |
| `nombre` | `total`, `muestra_2`, `RAX` |
| `natural` | `0`, `7`, `15` en decimal |
| `positivo` | `1`, `4`, `64` en decimal |
| `entero` | `-10`, `0`, `42`, `0xFF`, `0b0011` |
| `decimal` | `-0.5`, `2.0` |
| `texto` | `"Ken"`, `"nombre y apellido"`, `""` |

```ebnf
literal = entero | decimal | texto
ancho = "LW" | "MW" | "W" | "BW" | nombre
tamano = ancho | "ADDRESS"
signo = "SIGNED" | "UNSIGNED"
reg = "REG" nombre
constante = "CONSTANT" nombre
inmediato = entero | decimal | constante
valor = entero | constante | variable
```

Un `nombre` usado como `ancho` debe proceder de [DEFINE WIDTH](datos.md#anchos-con-nombre). Las formas que piden `valor` son enteras. `inmediato` admite además un decimal con la capacidad `FLOAT`. Una constante nombrada ocupa el lugar de un literal de la clase correspondiente. Los parámetros estructurales como el ID, la cantidad de elementos y la versión usan decimales sin signo.

## Secciones y orden

```ebnf
unidad = [ contrato ] ( datos [ codigo ] | codigo )
contrato = "SECTION CONTRACT" fin "USE CONTRACT 1" fin { clausula }
clausula = requisito | enlace | ancho_propio | seleccion_abi | seleccion_sistema
requisito = "REQUIRE FEATURE" capacidad fin
    | "REQUIRE EXTENSION" texto "VERSION" positivo fin
datos = "SECTION DATA" fin { declaracion }
declaracion = espacio | inicial | etiqueta | estructura | definicion | tabla
codigo = "SECTION CODE" fin { registro } { vinculacion }
    { local } [ entrada ] { linea } { secuencia }
vinculacion = importacion | publicacion | funcion | servicio | exportacion_externa
entrada = "ENTRY POINT" nombre fin
linea = punto | instruccion fin | invocacion | llamada_externa | bucle | decision
instruccion = movimiento | aritmetica | bits | prueba | salto | llamada
    | llamada_breve | retorno | opcional
```

Una unidad contiene `DATA`, `CODE` o ambas. Cada sección aparece a lo sumo una vez, en el orden mostrado. `SECTION` delimita la anterior. `ENTRY POINT`, si se escribe, nombra un `DEFINE POINT` del cuerpo principal. Las definiciones de secuencias siguen a ese cuerpo. Los vínculos `IMPORT` y `EXPORT` de la unidad se escriben en `CODE` antes de los locales. `RETURN` solo pertenece al cuerpo de una secuencia. Se admite como máximo una selección `USE ABI` y una `USE SYSTEM` por unidad. Los bloques `CALL FUNCTION` y `CALL SERVICE` terminan en `END CALL`. Una llamada `CALL SEQUENCE` ocupa una sola línea.

## Dónde continúa cada producción

| Producciones | Ficha |
| --- | --- |
| `archivo`, `proyecto`, `arquitectura`, `entorno` | [Fases del proyecto](fases.md#formas-de-los-archivos) |
| `enlace_forma` | [Enlaces del perfil](enlaces.md) |
| `variable`, `lugar`, `local`, `bucle`, `decision`, `firma_valores`, `llamada_breve`, `retorno` | [Uso cotidiano](fuente.md) |
| `directiva` | [Rendimiento](rendimiento.md) |
| `ancho_propio`, `espacio`, `inicial`, `etiqueta`, `estructura`, `sitio` | [Datos](datos.md) |
| `enlace`, `definicion`, `tabla`, `dato` | [Tablas](tablas.md) |
| `registro` | [Registros](registros.md) |
| `movimiento` | [Movimiento](movimiento.md) |
| `aritmetica`, `bits`, `prueba`, `condicion` | [Operaciones](operaciones.md) |
| `punto`, `salto`, `llamada`, `secuencia`, `importacion`, `publicacion` | [Control y secuencias](sequence.md) |
| `capacidad`, `opcional`, `invocacion` | [Capacidades](extensiones.md) |
| `seleccion_abi`, `funcion`, `firma`, `llamada_externa`, `exportacion_externa` | [Funciones y ABI](abi.md) |
| `seleccion_sistema`, `servicio` | [Servicios del sistema](sistemas.md) |

Para localizar las reglas por palabra clave y distinguir los errores de escritura de los que dependen de un perfil, consulta la [guía de revisión](revision.md).
