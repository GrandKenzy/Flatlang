# Movimiento de datos y direcciones

[Índice](../README.md) · [Notación](gramatica.md) · [Registros](registros.md)

## Seguir un valor

| Forma | Origen | Destino |
| --- | --- | --- |
| `SET REG 7 IN total` | Inmediato `7` | Registro `total` |
| `COPY REG total TO REG copia` | Registro `total` | Registro `copia` |
| `LOAD SPACE contador IN REG total` | Contenido de `contador` | Registro `total` |
| `STORE REG total IN SPACE contador` | Registro `total` | Contenido de `contador` |
| `LOAD ADDRESS OF SPACE contador IN REG cursor` | Dirección de `contador` | Registro `cursor` |

`SET REG` sigue la escritura de `SET SPACE`. Ambos nombran la clase de destino antes del valor. `LOAD` y `STORE` nombran las dos clases de operando. El lugar donde aparece `ADDRESS OF` distingue una dirección de los datos guardados en ella.

## Acceso por elemento y por dirección

```text
SECTION DATA
DEFINE SPACE W muestras COUNT 4
SET SPACE VALUES 3 5 8 13 IN muestras

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS dato
PROPERTY dato SIZE W
DEFINE REG FOR ROLE ADDRESS 0 AS cursor
PROPERTY cursor SIZE ADDRESS

LOAD SPACE muestras AT INDEX 2 IN REG dato
LOAD ADDRESS OF SPACE muestras IN REG cursor
LOAD MEMORY W AT REG cursor OFFSET 8 BYTES IN REG dato
STORE REG dato IN MEMORY W AT REG cursor OFFSET 12 BYTES
```

Las dos lecturas de datos nombran el tercer elemento. El índice cuenta elementos de cuatro bytes. El desplazamiento cuenta bytes desde la dirección del registro. `MEMORY` lleva el tamaño en la propia línea, porque una dirección por sí sola no expresa el ancho del dato.

## Formas

```ebnf
movimiento = asignacion | copia | carga | escritura | direccion | conversion
asignacion = "SET" [ "REG" ] inmediato "IN" nombre
copia = "COPY" variable "TO" variable
carga = "LOAD" acceso "IN" variable
escritura = "STORE" variable "IN" acceso
acceso = [ "VOLATILE" ] ( lugar | memoria )
memoria = "MEMORY" tamano "AT" variable [ "OFFSET" entero "BYTES" ]
direccion = "LOAD ADDRESS OF" lugar "IN" variable
conversion = ( "ZERO EXTEND" | "SIGN EXTEND" | "TRUNCATE" ) variable "TO" variable
```

Las formas `variable` y `lugar` permiten escribir [el nombre directamente](fuente.md#valores-locales-y-memoria), como en `LOAD contador IN total` y `STORE total IN contador`. `SET REG` exige que el nombre sea un registro. `SET` sin calificador se dirige a un local o registro. El acceso admite los índices y campos de [Datos](datos.md). La dirección requiere el tamaño `ADDRESS`. Un desplazamiento puede llevar signo, como `OFFSET -4 BYTES`. `VOLATILE` es un calificador explícito del acceso. La forma `LOAD VOLATILE MEMORY LW AT REG cursor IN REG dato` identifica una lectura de un byte.

## Pasar datos a una interfaz

| Operando de llamada | Qué recibe el otro extremo |
| --- | --- |
| `WITH REG total` | El valor del registro |
| `WITH CONTENT OF SPACE contador` | El dato almacenado con su ancho declarado |
| `WITH ADDRESS OF SPACE contador` | La dirección del espacio |
| `WITH VALUE 4` | Un inmediato del tipo que pide la firma |

Un resultado puede nombrar `GIVING REG total` o `GIVING SPACE contador`. La [firma de ejemplo](transporte.md#un-destino-sin-registros-de-64-bits) muestra una transferencia entre un espacio de 64 bits y dos registros de 32 bits del destino.

## Cambiar el ancho de forma visible

```text
ZERO EXTEND REG octeto TO REG total
SIGN EXTEND REG muestra TO REG amplio
TRUNCATE REG total TO REG octeto
```

La copia y las transferencias escalares ordinarias exigen anchos coincidentes. Las dos primeras formas de conversión nombran un destino más ancho. La última nombra uno más estrecho. El ancho de cada registro figura en `PROPERTY`. Para cargar un byte en un registro ancho se pueden escribir una carga a un registro `LW` y una extensión explícita.
