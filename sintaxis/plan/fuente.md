# Escribir el programa

[Índice](../README.md) · [Proyecto](fases.md) · [Secuencias](sequence.md) · [Gramática](gramatica.md)

La regla de lectura es **declarar cada dato una vez y volver a usar su nombre**. El texto muestra dónde se lee o guarda memoria, qué valores entran en una secuencia y qué se devuelve al terminar.

## Dos archivos que se leen juntos

[principal.flang](../../ejemplos/principal.flang) nombra las muestras y dos valores locales. El proyecto ya conoce las firmas de `sumar` e `imprimir`.

```text
SECTION DATA
DEFINE SPACE W muestras WITH 3, 5, 8, 13
DEFINE SPACE mensaje WITH "Suma correcta"

SECTION CODE
LOCAL W suma
LOCAL W estado

CALL sumar WITH muestras GIVING suma
IF suma IS EQUAL TO 29
    CALL imprimir WITH ADDRESS OF mensaje GIVING estado
END IF
```

[sumar.flang](../../ejemplos/sumar.flang) indica qué recibe la secuencia y qué necesita del destino.

```text
SECTION CODE
EXPORT SEQUENCE sumar

DEFINE SEQUENCE sumar
    TAKES datos AS SERIES OF W
    RETURNS W
    PREFER INLINE
    REQUIRE NO SPILLS

    LOCAL W total WITH 0
    FOR EACH muestra IN datos
        ADD muestra TO total
    END FOR
    RETURN total
END SEQUENCE
```

Leer `muestra` dentro del bucle da el valor del elemento actual. `total` pertenece a esa llamada. Las dos líneas de rendimiento pueden omitirse si el autor solo necesita expresar el cálculo.

## Qué se deduce de la declaración

| Escritura | Dato que ya se conoce |
| --- | --- |
| `DEFINE SPACE W muestras WITH 3, 5, 8, 13` | Cuatro elementos `W`, 16 bytes en total |
| `DEFINE SPACE mensaje WITH "Ken"` | Serie de cuatro `LW` contando el cero final, etiqueta `str` |
| `LOCAL W total WITH 0` | Acumulador de 32 bits con valor inicial cero |
| `FOR EACH muestra IN datos` | El elemento hereda el tipo de la serie |
| `ADD muestra TO total` | Ambos operandos tienen nombre y ancho |
| `CALL sumar WITH muestras GIVING suma` | La firma pide una serie de `W` y devuelve un `W` |
| `CALL imprimir WITH ADDRESS OF mensaje GIVING estado` | La interfaz publicada pide una dirección y devuelve un entero |
| `GIVING DISCARD` | El autor descarta expresamente esa posición del resultado |

La fuente fija los anchos numéricos y la clase de almacenamiento. Los nombres lógicos van en `LOCAL`. Los nombres destinados a ocupar memoria se declaran con `DEFINE SPACE`. Si hace falta una vista física exacta, sigue disponible [DEFINE REG](registros.md).

## Valores locales y memoria

```text
SECTION DATA
DEFINE SPACE W contador WITH 7

SECTION CODE
LOCAL W actual
LOAD contador IN actual
ADD 1 TO actual
STORE actual IN contador
```

Una declaración `LOCAL` se escribe al principio del cuerpo principal o de una secuencia. Su nombre vive en ese cuerpo. La inicialización se indica con `WITH`. Un local sin inicializador debe recibir un valor antes de leerse. Un `SPACE` conserva su inicialización en cero.

`LOAD` nombra la lectura, `STORE` la escritura y `ADDRESS OF` la dirección. `ADD 1 TO contador` sería incorrecto aquí porque `contador` es memoria. Dentro de una operación escalar se puede omitir `REG` cuando el nombre ya identifica un registro. `REG` escrito de forma explícita exige un registro declarado. Un local permite que el destino elija dónde mantener el valor.

```ebnf
local = "LOCAL" tamano nombre [ "WITH" inmediato ] fin
variable = nombre | reg
lugar = [ "SPACE" ] nombre [ "AT INDEX" indice ] [ "FIELD" nombre ]
```

`variable` designa un local, un parámetro escalar, un elemento de iteración o un registro. Los parámetros y elementos son de lectura. Para actualizarlos se copia el valor a un destino modificable. `lugar` designa memoria nombrada. Las formas explícitas que exigen `sitio` mantienen la palabra `SPACE`. En ambos casos el nombre debe existir. Una errata no introduce una variable.

## Series y decisiones

```ebnf
bucle = "FOR EACH" nombre "IN" nombre fin linea { linea } "END FOR" fin
decision = "IF" condicion fin linea { linea }
    [ "ELSE" fin linea { linea } ] "END IF" fin
```

`FOR EACH` recorre en orden una serie declarada o un parámetro `SERIES OF`. El nombre del elemento solo existe entre la cabecera y `END FOR`. La serie aporta su número de elementos. La declaración de la serie incluye la capacidad completa, incluido el terminador de una cadena almacenada. Una serie de longitud cero no aporta elementos.

`IF` usa las mismas [condiciones](operaciones.md#una-comparación-con-dos-usos) que `BRANCH`. Los bloques se pueden anidar dentro de un cuerpo principal o de una secuencia. Los puntos declarados dentro de un bloque pertenecen a ese bloque. Se puede saltar a un punto del mismo bloque o de uno exterior del mismo cuerpo. Un salto desde fuera hacia el interior dejaría sin definir el contexto local y se rechaza.

```text
IF actual IS GREATER THAN 100 AS UNSIGNED
    SET 100 IN actual
ELSE
    ADD 1 TO actual
END IF
```

## Firmas de valores

```ebnf
firma_valores = toma { toma } [ devoluciones ] | devoluciones
toma = "TAKES" nombre "AS" ( tamano | "SERIES OF" ancho ) fin
devoluciones = "RETURNS" tamano { "," tamano } fin
retorno = "RETURN" aporte { "," aporte } | "RETURN FROM SEQUENCE"
llamada_breve = "CALL" nombre [ "WITH" aporte { "," aporte } ]
    [ "GIVING" receptor { "," receptor } ]
aporte = nombre | inmediato | "ADDRESS OF" lugar | "COUNT OF" nombre
receptor = nombre | "DISCARD"
```

La primera parte de [DEFINE SEQUENCE](sequence.md#formas) admite una firma de valores o una interfaz explícita de registros. Los parámetros son locales a la secuencia. La cantidad y el orden de `RETURNS`, `RETURN` y `GIVING` coinciden. Cada camino que devuelve valores usa `RETURN` con la lista correspondiente. Una secuencia sin resultados usa `RETURN FROM SEQUENCE`. `END SEQUENCE` cierra el texto.

`SERIES OF W` describe una vista de los elementos y su cantidad. Permite recorrer la reserva original sin pedir una segunda copia de la serie. `COUNT OF datos` aporta a una llamada o un retorno la cantidad de elementos de la vista. El destino de esa posición debe ser un entero sin signo capaz de representar la cantidad. El contrato interno mantiene esa cantidad junto a la vista. Al cruzar una ABI se especifican por separado la dirección y el contador que pide la firma.

```text
DEFINE SEQUENCE extremos
    TAKES primero AS W
    TAKES segundo AS W
    RETURNS W, W

    IF primero IS LESS THAN segundo AS UNSIGNED
        RETURN primero, segundo
    ELSE
        RETURN segundo, primero
    END IF
END SEQUENCE
```

Con dos locales `W` declarados, la llamada se escribe `CALL extremos WITH 8, 3 GIVING menor, mayor`. Para quedarse solo con el menor se escribe `CALL extremos WITH 8, 3 GIVING menor, DISCARD`.

## Una llamada por nombre

`CALL nombre` utiliza una firma conocida por la fuente, una exportación de otra unidad del proyecto o un alias de `EXPOSE`. El tipo de destino está en la declaración. Cada entrada se contrasta con su parámetro y cada salida con su receptor. Para una serie se usa el nombre de la serie. Para una dirección de memoria se escribe `ADDRESS OF`. Un espacio escalar en posición de valor aporta su contenido. Un receptor `SPACE` nombrado recibe el resultado en memoria.

Las formas por bloques [CALL FUNCTION](abi.md#escribir-la-llamada) y [CALL SERVICE](sistemas.md) dejan visibles todas las posiciones cuando interesa detallarlas. Para las secuencias que publican `READS`, `WRITES`, `UPDATES` o `CLOBBERS` se conserva `CALL SEQUENCE nombre`. Un registro explícito ya está nombrado en esa interfaz.

Las palabras `WITH` y `GIVING` se omiten cuando sus listas están vacías. Los literales numéricos toman el ancho que pide un parámetro. Un valor ya declarado mantiene su ancho. Si la firma requiere otro ancho, la [conversión](movimiento.md#cambiar-el-ancho-de-forma-visible) debe figurar en la fuente.
