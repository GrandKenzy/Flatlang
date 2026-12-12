# Cuando un valor ocupa más de una ubicación

[Índice](../README.md) · [Perfil de interfaces](perfil-interfaces.md) · [Firmas](abi.md)

La firma pública enumera **valores**. El perfil describe dónde viajan sus partes. Si una ABI devuelve un valor de 64 bits en dos registros de 32, la firma sigue teniendo un solo `RESULT` de 64 bits. Si devuelve dos enteros independientes, la firma tiene dos líneas `RESULT`.

## Un ejemplo para una ABI propia

La convención ficticia `"demo.32"` usa direcciones de 32 bits. El ejemplo publica un argumento de 64 bits en dos registros, un entero en la pila y un resultado de 64 bits mediante un puntero de retorno. También declara un segundo resultado de 32 bits.

```text
SECTION CODE
IMPORT FUNCTION medir FROM "instrumentos" SYMBOL "sample" USING ABI "demo.32"
    PARAMETER instante AS UNSIGNED BW
    PARAMETER canal AS UNSIGNED W
    RESULT lectura AS UNSIGNED BW
    RESULT estado AS SIGNED W
END IMPORT
```

| Valor de la firma | Ubicación en la convención del ejemplo |
| --- | --- |
| `instante`, bits 0 a 31 | `A0` |
| `instante`, bits 32 a 63 | `A1` |
| `canal` | Cuatro bytes desde el desplazamiento 8 respecto de la pila al entrar |
| `lectura` | Ocho bytes en la dirección entregada en `P0` |
| `estado` | `A0` al volver |

El puntero de transporte en `P0` es parte de la convención. Se conservan dos parámetros y dos resultados en la fuente. Si la función recibe una dirección como dato de su propia firma, se declara en cambio un `PARAMETER … AS ADDRESS`.

## Tablas adicionales

Los fragmentos pertenecen a un perfil didáctico independiente. Presuponen vistas `A0`, `A1` y `P0` de 32 bits en el banco `GP`. El bloque amplía los enlaces de [flat_interfaces](perfil-interfaces.md#selección-de-convenciones-y-firmas) para este ejemplo.

```rif
@block flat_interfaces:
    default_abi "demo.32"
    conventions "DemoConventions"
    functions "DemoFunctions"
    slots "DemoSlots"
    parts "DemoParts"
    effects "DemoEffects"
@end

@TABLE DemoConventions
| abi_key | kind | spec | stack_alignment_bytes | home_bytes |
| "demo.32" | "FUNCTION" | "Demo de transporte 32" | 8 | 0 |
@END

@TABLE DemoFunctions
| library | symbol | abi_key | signature | outcome |
| "instrumentos" | "sample" | "demo.32" | "sample32" | "RETURN" |
@END

@TABLE DemoSlots
| signature | direction | ordinal | label | type_spec | bank | view_name |
| "sample32" | "IN" | 0 | "instante" | "UNSIGNED BW" | "" | "" |
| "sample32" | "IN" | 1 | "canal" | "UNSIGNED W" | "" | "" |
| "sample32" | "OUT" | 0 | "lectura" | "UNSIGNED BW" | "" | "" |
| "sample32" | "OUT" | 1 | "estado" | "SIGNED W" | "GP" | "A0" |
@END

@TABLE DemoParts
| signature | direction | ordinal | value_bit | bits | place | bank | view_name | offset_bytes |
| "sample32" | "IN" | 0 | 0 | 32 | "REG" | "GP" | "A0" | 0 |
| "sample32" | "IN" | 0 | 32 | 32 | "REG" | "GP" | "A1" | 0 |
| "sample32" | "IN" | 1 | 0 | 32 | "STACK" | "" | "" | 8 |
| "sample32" | "OUT" | 0 | 0 | 64 | "INDIRECT" | "GP" | "P0" | 0 |
@END

@TABLE DemoEffects
| abi_key | bank | view_name | effect |
| "demo.32" | "GP" | "A0" | "VOLATILE" |
| "demo.32" | "GP" | "A1" | "VOLATILE" |
| "demo.32" | "GP" | "P0" | "PRESERVED" |
@END
```

## Cómo leer las columnas

Una posición de `Slots` usa una vista directa o deja vacías ambas celdas de ubicación y remite a `parts`. La clave común es `signature`, `direction` y `ordinal`. El campo `value_bit` distingue las partes.

- `value_bit` cuenta desde el bit menos significativo del valor. `bits` indica la longitud de esa parte. Los intervalos de cada posición cubren su ancho sin huecos ni solapamientos.
- `REG` nombra una vista. El desplazamiento en bytes es cero. Para distinguir mitades de un registro se publican vistas precisas en el perfil.
- `STACK` mide `offset_bytes` desde el puntero de pila que observa el receptor al entrar en la llamada. Se escribe un desplazamiento en bytes, con signo si procede.
- `INDIRECT` mide `offset_bytes` desde la dirección que transporta la vista citada al entrar. El ancho de la vista corresponde a `ADDRESS`. El campo `bits` mide el dato en memoria.
- `effects` describe qué vistas pueden cambiar (`VOLATILE`), cuáles se conservan (`PRESERVED`) y cuáles quedan reservadas (`RESERVED`). La clave es la convención, el banco y la vista. Las vistas solapadas deben tener un acuerdo coherente para sus bits comunes. Una fila ausente deja esa información a la especificación de la ABI.

Las ubicaciones de transporte y los operandos disponibles en la fuente se comprueban por separado. Este ejemplo solo declara la importación. Para recoger `lectura` con `GIVING REG`, un programa necesitaría una vista de 64 bits. Si el perfil únicamente ofrece registros de 32 bits, se puede usar [GIVING SPACE](abi.md#escribir-la-llamada) con un espacio de 64 bits.

## Un destino sin registros de 64 bits

Esta unidad completa usa el perfil ficticio anterior. El primer argumento se encuentra en memoria. La dirección física para entregar el resultado indirecto pertenece a la convención, mientras el programa nombra el espacio de destino.

```text
SECTION DATA
DEFINE SPACE BW marca ALIGN 8 BYTES
SET SPACE 300 IN marca
DEFINE SPACE BW medida ALIGN 8 BYTES
DEFINE SPACE W estado_local

SECTION CODE
IMPORT FUNCTION medir FROM "instrumentos" SYMBOL "sample" USING ABI "demo.32"
    PARAMETER instante AS UNSIGNED BW
    PARAMETER canal AS UNSIGNED W
    RESULT lectura AS UNSIGNED BW
    RESULT estado AS SIGNED W
END IMPORT

DEFINE POINT inicio
    CALL FUNCTION medir
        WITH CONTENT OF SPACE marca
        WITH VALUE 3
        GIVING SPACE medida
        GIVING SPACE estado_local
    END CALL

DEFINE POINT espera
    GOP espera
```

`WITH CONTENT OF SPACE marca` entrega los 64 bits del dato. `WITH ADDRESS OF SPACE marca` entregaría una dirección de 32 bits y sería incompatible con la firma. `GIVING SPACE medida` conserva una sola posición de resultado. La segunda posición corresponde a `estado_local`.
