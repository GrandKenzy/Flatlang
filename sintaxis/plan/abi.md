# Funciones externas y convenciones de llamada

[Índice](../README.md) · [Gramática](gramatica.md) · [Servicios del sistema](sistemas.md) · [Perfil](perfil-interfaces.md)

Una ABI es el acuerdo binario entre quien llama y quien recibe la llamada. Para escribir una función en FlatLang basta con conocer su **firma** y contar con un perfil que publique la convención adecuada. La firma describe los argumentos y resultados. El perfil identifica las ubicaciones físicas, los requisitos de pila y los registros que pueden cambiar.

En un proyecto se puede [publicar la firma una vez](fases.md#phasesystem). Cada fuente usa entonces la forma `CALL imprimir WITH ADDRESS OF saludo GIVING estado`. Esta ficha detalla la declaración explícita para describir una función nueva.

## Llamar a una función de C

Esta unidad declara la función `puts` con el nombre local `imprimir`. El ejemplo presupone un perfil con una biblioteca lógica `"c"`, una ABI predeterminada para C y un `int` de 32 bits.

```text
SECTION DATA
DEFINE SPACE LW saludo COUNT 4
SET SPACE "Ken" IN saludo

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS estado
PROPERTY estado SIZE W

IMPORT FUNCTION imprimir FROM "c" SYMBOL "puts"
    PARAMETER texto AS ADDRESS TO LW FOR READ UNTIL ZERO
    RESULT codigo AS SIGNED W
END IMPORT

DEFINE POINT inicio
    CALL FUNCTION imprimir
        WITH ADDRESS OF SPACE saludo
        GIVING REG estado
    END CALL

DEFINE POINT espera
    GOP espera
```

`saludo` contiene `4B 65 6E 00`. `WITH ADDRESS OF SPACE saludo` pasa la dirección del primer byte. `UNTIL ZERO` describe la cadena que espera el receptor. `puts` escribe el texto y un salto de línea. Su resultado es un entero de estado. El punto `espera` deja visible el destino posterior a la llamada. Este ejemplo de sintaxis presupone un entorno que ya ofrece la biblioteca.

## Cuándo escribir la ABI

| Situación | Forma | Alcance |
| --- | --- | --- |
| El perfil ya publica la ABI apropiada | Omitir el selector | Funciones externas de la unidad |
| La unidad entera usa una ABI específica | `USE ABI "aapcs64"` | Cabecera `SECTION CONTRACT` |
| Una función tiene otra convención | `USING ABI "pruebas.doble"` | Esa importación o exportación |

La cláusula local tiene prioridad sobre `USE ABI` y esta sobre la opción del perfil. La unidad admite una sola línea `USE ABI`. Los identificadores son claves exactas publicadas por el destino. Si una clave explícita falta, hay un error de contrato. Si se omiten ambas cláusulas y el perfil carece de ABI predeterminada, se requiere una selección únicamente al declarar funciones externas.

```text
SECTION CONTRACT
USE CONTRACT 1
USE ABI "aapcs64"

SECTION CODE
IMPORT FUNCTION medir FROM "sensores" SYMBOL "leer_par" USING ABI "pruebas.doble"
    PARAMETER canal AS UNSIGNED W
    RESULT lectura AS UNSIGNED W
    RESULT estado AS SIGNED W
END IMPORT
```

`"pruebas.doble"` es una convención ficticia con dos posiciones de retorno. Para recoger las dos salidas se escriben dos líneas `GIVING REG` en orden. Una ABI con una sola posición de retorno compatible no satisface esta firma. Las llamadas [entre secuencias](sequence.md) y [a servicios](sistemas.md) mantienen sus propias interfaces.

## Formas de la firma

```ebnf
seleccion_abi = "USE ABI" texto fin
abi_local = "USING ABI" texto
funcion = "IMPORT FUNCTION" nombre "FROM" texto "SYMBOL" texto [ abi_local ] fin
    firma "END IMPORT" fin
firma = { parametro } ( { resultado_firma } | "NO RETURN" fin )
parametro = "PARAMETER" nombre "AS" tipo_externo fin
resultado_firma = "RESULT" nombre "AS" tipo_externo fin
tipo_externo = signo ancho | "FLOAT" ancho | puntero
puntero = "ADDRESS" [ "TO" referencia "FOR" permiso [ limite ] ]
referencia = ancho | "LAYOUT" nombre
permiso = "READ" | "WRITE" | "READ WRITE"
limite = "UNTIL ZERO" | "COUNTED BY" nombre
```

Los parámetros y resultados tienen nombres únicos dentro de cada firma. El orden escrito determina sus posiciones. Una firma vacía describe una llamada sin argumentos ni resultados que puede volver. `NO RETURN` declara que la interfaz carece de retorno al llamador. Es incompatible con cualquier línea `RESULT`.

| Forma | Lectura |
| --- | --- |
| `SIGNED W`, `UNSIGNED BW` | Entero de 32 bits con signo o de 64 bits sin signo |
| `FLOAT W` | Flotante de 32 bits. Requiere `FLOAT` y un formato acordado por el perfil |
| `ADDRESS` | Dirección opaca del ancho publicado por el destino |
| `ADDRESS TO LW FOR READ UNTIL ZERO` | Lectura de bytes hasta el terminador cero |
| `ADDRESS TO LW FOR WRITE COUNTED BY capacidad` | Destino de escritura con una cantidad de bytes indicada por otro parámetro |
| `ADDRESS TO LAYOUT lectura FOR READ WRITE` | Dirección de una estructura con campos y posiciones declarados |

Los permisos se leen desde el receptor. `COUNTED BY` nombra un parámetro entero sin signo de la misma firma, incluso si se declara después. Cuenta elementos del tipo apuntado. `UNTIL ZERO` se reserva para `LW` con permiso de lectura. Ambos calificadores describen el contrato del puntero y añaden cero argumentos. El tamaño de una dirección procede del perfil. El tamaño del contador se escribe por separado.

## Escribir la llamada

```ebnf
llamada_externa = "CALL" ( "FUNCTION" | "SERVICE" ) nombre fin
    { argumento_externo } { salida_externa } "END CALL" fin
argumento_externo = "WITH" ( reg | "VALUE" inmediato | "ADDRESS OF" sitio
    | "CONTENT OF" sitio ) fin
salida_externa = ( "GIVING" ( reg | sitio ) | "DISCARD RESULT" ) fin
```

Cada `WITH` corresponde a un parámetro y cada `GIVING` o `DISCARD RESULT` ocupa una posición de resultado. Las entradas preceden a las salidas. `END CALL` cierra también las llamadas sin argumentos. Para la firma de `medir`, este fragmento conserva la lectura y descarta el estado.

```text
CALL FUNCTION medir
    WITH VALUE 2
    GIVING REG dato
    DISCARD RESULT
END CALL
```

- `WITH VALUE` aporta un inmediato numérico de la clase y el ancho declarados. Debe caber en el tipo de la firma.
- `WITH REG` usa un registro del ancho correspondiente. Para un puntero se usa `SIZE ADDRESS`.
- `WITH ADDRESS OF` nombra el espacio, elemento o campo cuya dirección se entrega. `WITH CONTENT OF SPACE` entrega el valor escalar almacenado. También se puede escribir [LOAD](movimiento.md) y pasar el registro por separado.
- `GIVING REG` o `GIVING SPACE` identifica el registro o el espacio escalar que recibe el resultado. Esto permite nombrar un valor que la ABI transporta [en varias partes](transporte.md). La firma acuerda la clase y el ancho exactos. Las conversiones de ancho se escriben aparte.

Los nombres del programa designan los operandos de la llamada. Su ubicación en la frontera binaria se consulta en el perfil. Un registro fijado por ID sigue designando esa vista física. La firma por sí sola no garantiza una llamada libre de movimientos de datos.

## Ofrecer una secuencia a otra aplicación

Esta unidad expone `sumar` con el símbolo externo `"flat_sum"`. Un consumidor con dos enteros sin signo de 32 bits y un resultado del mismo tipo puede describir la misma firma.

```text
SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS acumulado
PROPERTY acumulado SIZE W
DEFINE REG FOR ROLE WORK 1 AS incremento
PROPERTY incremento SIZE W

EXPORT FUNCTION "flat_sum" FROM SEQUENCE sumar
    PARAMETER base AS UNSIGNED W IN REG acumulado
    PARAMETER aumento AS UNSIGNED W IN REG incremento
    RESULT suma AS UNSIGNED W FROM REG acumulado
END EXPORT

DEFINE SEQUENCE sumar
    UPDATES REG acumulado
    READS REG incremento
    ADD REG incremento TO REG acumulado
    RETURN FROM SEQUENCE
END SEQUENCE
```

```ebnf
exportacion_externa = "EXPORT FUNCTION" texto "FROM SEQUENCE" nombre [ abi_local ] fin
    { entrada_exportada } ( { salida_exportada } | "NO RETURN" fin ) "END EXPORT" fin
entrada_exportada = "PARAMETER" nombre "AS" tipo_externo "IN" reg fin
salida_exportada = "RESULT" nombre "AS" tipo_externo "FROM" reg fin
```

`IN REG` vincula una entrada con `READS` o `UPDATES`. `FROM REG` vincula una salida con `WRITES` o `UPDATES`. Un registro `CLOBBERS` es temporal. Cada entrada o salida de la secuencia aparece una vez en la dirección correspondiente. `NO RETURN` excluye una secuencia que escriba `RETURN FROM SEQUENCE`. Para publicar una secuencia entre unidades FlatLang sigue disponible [EXPORT SEQUENCE](sequence.md#interfaz-entre-unidades).

## La misma firma en dos convenciones

En `puts`, el único parámetro es una dirección y el resultado es un `int`. Para estos ejemplos se usan direcciones de 64 bits y enteros `int` de 32 bits. Los nombres entre comillas son claves propuestas para los perfiles.

| Perfil | Entrada de la función | Parte significativa del resultado |
| --- | --- | --- |
| `"aapcs64"` con AArch64 LP64 | `X0` | `W0` |
| `"ms.x64"` con Microsoft x64 | `RCX` | 32 bits bajos de `RAX` |

Además de los registros, la convención define obligaciones de pila y conservación. La tabla solo compara la firma mostrada. En el primer borrador las firmas tienen aridad fija. Para compartir una estructura se pasa una dirección a un `LAYOUT` acordado. Los argumentos variádicos, la clasificación de estructuras por valor y las llamadas indirectas aún carecen de una forma común.

Referencias para contrastar el ejemplo · [Firma de puts](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/puts-putws?view=msvc-170) · [AAPCS64, paso de parámetros y retorno](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst) · [Convención x64 de Microsoft](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170).
