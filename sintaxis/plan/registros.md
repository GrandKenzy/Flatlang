# Registros y anchos

[Índice](../README.md) · [Notación](gramatica.md) · [Perfil RIF](rif.md)

Para un valor de trabajo basta con `LOCAL W total WITH 0`. El [nombre local](fuente.md#valores-locales-y-memoria) deja al destino elegir la ubicación. Las siguientes formas permiten fijar una función de registro o una vista exacta cuando la interfaz lo requiere.

## Elegir por función

```text
SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W
DEFINE REG FOR ROLE ADDRESS 0 AS cursor
PROPERTY cursor SIZE ADDRESS
```

`WORK 0` es el primer recurso de trabajo solicitado por el programa. El perfil indica qué vista ofrece para ese rol y ese ancho. El nombre `total` permanece igual aunque cambie el destino. La misma fuente puede pedir `W` para el dato y `ADDRESS` para la dirección.

| Rol | Uso | Propiedad escrita |
| --- | --- | --- |
| `WORK` | Datos enteros, índices o resultados de pruebas | `SIZE` con un ancho fijo |
| `ADDRESS` | Direcciones | `SIZE ADDRESS` |
| `FLOAT` | Escalares de punto flotante | `SIZE` con un ancho del perfil |
| `VECTOR` | Conjunto de elementos de igual ancho | `LANES` con cantidad y ancho de cada elemento |

Cada rol tiene su propia numeración desde cero. Un perfil puede asignar varios roles al mismo banco. El perfil indica qué vistas comparten almacenamiento.

## Elegir por ID

```text
SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW
```

En esta forma, el nombre es el de la vista publicada en el banco predeterminado. También se puede nombrar un banco concreto, por ejemplo `DEFINE REG 0 V0 IN BANK SIMD`. El perfil determina los IDs y las vistas de cada banco.

`PROPERTY RAX SIZE BW` pide los 64 bits de `RAX`. **`PROPERTY RAX SIZE W` es un error de ancho** si esa vista mide 64 bits. Para usar `EAX` se escribe su propia declaración según el perfil. Esta precisión cierra la cuestión de las vistas planteada en [PROPERTY](../property.md).

## Vistas con nombres especiales

Si el nombre físico contiene signos o coincide con una palabra reservada, se puede citar y dar un nombre local a la vista. Este perfil ficticio llama `$3` al registro y `cpu.int` al banco.

```text
DEFINE REG 3 VIEW "$3" IN BANK "cpu.int" AS origen
PROPERTY origen SIZE W
```

## Formas

```ebnf
registro = "DEFINE REG" seleccion fin "PROPERTY" nombre propiedad fin
seleccion = fisico | vista_citada | "FOR ROLE" rol natural "AS" nombre
fisico = natural nombre [ "IN BANK" nombre ]
vista_citada = natural "VIEW" texto "IN BANK" texto "AS" nombre
rol = "WORK" | "ADDRESS" | "FLOAT" | "VECTOR"
propiedad = "SIZE" tamano | "LANES" positivo "OF" ancho
```

Cada `PROPERTY` sigue a su `DEFINE REG` y repite el nombre elegido. Esto deja visible el ancho en la misma pareja de líneas. Una vista vectorial de cuatro elementos de 32 bits se escribe `PROPERTY datos LANES 4 OF W`. Las formas de flotantes y vectores se describen en [Capacidades](extensiones.md).

La escritura por rol mantiene los nombres propios del destino en el perfil. La forma por ID resulta útil cuando el programa necesita una vista exacta. La declaración de un registro deja su contenido sin especificar. Para indicar un valor se escribe [SET REG](movimiento.md). En la firma de una [secuencia](sequence.md), un registro de entrada recibe su valor de quien llama. En una llamada externa, `WITH` y `GIVING` nombran los operandos locales. La [tabla de posiciones](perfil-interfaces.md#posiciones-de-entrada-y-salida) indica los registros que usa la interfaz física.
