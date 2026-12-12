# Tablas de interfaz para un destino

[Índice](../README.md) · [Perfil RIF](rif.md) · [Funciones](abi.md) · [Servicios](sistemas.md)

Estas tablas son una **propuesta de intercambio de metadatos**. El ejemplo da a las unidades de `puts` y `write` un perfil ilustrativo de AArch64 Linux LP64. Las muestras describen dos firmas concretas. Una implementación completa de la plataforma necesita además sus reglas de llamada, enlace y emisión.

## Información que necesita la fuente

| Elemento de la fuente | Información que aporta el perfil |
| --- | --- |
| `PROPERTY … SIZE ADDRESS` | Ancho de dirección y vista admitida |
| `USE ABI` o `USING ABI` | Clave de una convención de funciones |
| `FROM "c" SYMBOL "puts"` | Biblioteca lógica, nombre de enlace y firma |
| `USE SYSTEM "linux"` | Conjunto de servicios de ese entorno |
| `IMPORT SERVICE escribir AS "write"` | Selector, convenio de servicio, firma y representación del error |
| `WITH` y `GIVING` | Orden de entradas y salidas, tipos y ubicaciones en la interfaz |

En RIF, el bloque `@block abi` ya permite seleccionar tablas de recetas de reubicación. Para las convenciones de llamada se propone el bloque genérico `@block flat_interfaces`. Es opcional en proyectos que usan únicamente el vocabulario básico.

## Vista mínima del destino

Las tablas siguientes forman un ejemplo independiente del perfil A de [Registros](rif.md#tablas-del-perfil). Los fragmentos se leen juntos, en orden. Los ID de vista son locales al perfil.

```rif
@block config:
    section text "rx"
    section data "rw"
    default text
    word_size 64
    address_size 64
    byte_order "little"
    bit_order "msb"
@end

@block flatlang:
    contract 1
    code "text"
    data "data"
    default_bank "GP"
    views "ArmViews"
    roles "ArmRoles"
@end

@TABLE ArmViews
| bank | reg_id | view_name | family | lanes | width_bits |
| "GP" | 0 | "W0" | "R0" | 1 | 32 |
| "GP" | 0 | "X0" | "R0" | 1 | 64 |
| "GP" | 1 | "X1" | "R1" | 1 | 64 |
| "GP" | 2 | "X2" | "R2" | 1 | 64 |
| "GP" | 8 | "W8" | "R8" | 1 | 32 |
@END

@TABLE ArmRoles
| role_name | slot | bank | view_name |
| "WORK" | 0 | "GP" | "W0" |
| "WORK" | 0 | "GP" | "X0" |
| "ADDRESS" | 0 | "GP" | "X1" |
@END
```

Los dos ejemplos son unidades independientes. `WORK 0` con `SIZE W` selecciona `W0` para el estado de `puts`. Con `SIZE BW` selecciona `X0` para la respuesta de `write`. Ambas vistas comparten la familia `R0`. El perfil no ofrece dos registros independientes en esa misma familia.

## Selección de convenciones y firmas

```rif
@block flat_interfaces:
    default_abi "aapcs64"
    default_system "linux"
    conventions "Conventions"
    functions "Functions"
    services "Services"
    slots "Slots"
@end

@TABLE Conventions
| abi_key | kind | spec | stack_alignment_bytes | home_bytes |
| "aapcs64" | "FUNCTION" | "AAPCS64 LP64" | 16 | 0 |
| "linux.arm64" | "SERVICE" | "Linux arm64 native" | 0 | 0 |
@END

@TABLE Functions
| library | symbol | abi_key | signature | outcome |
| "c" | "puts" | "aapcs64" | "c_puts" | "RETURN" |
@END

@TABLE Services
| system_key | service_key | abi_key | signature | selector | bank | view_name | outcome | error_form |
| "linux" | "write" | "linux.arm64" | "linux_write" | 64 | "GP" | "W8" | "RETURN" | "NEGATIVE" |
@END
```

- `default_abi` y `default_system` son independientes y opcionales. Cada enlace de tabla presente identifica una tabla del perfil. Un perfil sin bibliotecas o sin servicios puede omitir la tabla correspondiente y su selector predeterminado.
- `Conventions` usa la clave única `abi_key`. `kind` distingue funciones de servicios. `spec` identifica la convención completa, incluidas las reglas de conservación. Para funciones, `stack_alignment_bytes` mide la alineación exigida en la interfaz pública y `home_bytes` el área fija de argumentos que reserva el llamador. En la fila de servicio, los ceros indican que esas dos columnas de llamada a función no aplican.
- `Functions` identifica una firma por biblioteca, símbolo y convención. La clave `"c"` designa la biblioteca que publica el perfil. El nombre de un archivo físico pertenece a la configuración del destino.
- `Services` usa las claves de sistema y de servicio. El selector numérico y su vista pertenecen a este ejemplo de interfaz directa. `NEGATIVE` identifica un error en el resultado con signo. Otros proveedores pueden publicar un estado separado como otra salida.
- `outcome` admite `RETURN` o `NO RETURN`. `signature` nombra el conjunto de posiciones que se detalla a continuación.

## Posiciones de entrada y salida

```rif
@TABLE Slots
| signature | direction | ordinal | label | type_spec | bank | view_name |
| "c_puts" | "IN" | 0 | "texto" | "ADDRESS TO LW FOR READ UNTIL ZERO" | "GP" | "X0" |
| "c_puts" | "OUT" | 0 | "codigo" | "SIGNED W" | "GP" | "W0" |
| "linux_write" | "IN" | 0 | "archivo" | "UNSIGNED W" | "GP" | "W0" |
| "linux_write" | "IN" | 1 | "datos" | "ADDRESS TO LW FOR READ COUNTED BY cantidad" | "GP" | "X1" |
| "linux_write" | "IN" | 2 | "cantidad" | "UNSIGNED BW" | "GP" | "X2" |
| "linux_write" | "OUT" | 0 | "codigo" | "SIGNED BW" | "GP" | "X0" |
@END
```

La clave de una posición es `signature`, `direction` y `ordinal`. Entradas y salidas empiezan en cero por separado. La etiqueta de columna `label` da un nombre local a cada posición. `COUNTED BY cantidad` enlaza la segunda entrada de `linux_write` con la tercera. Una fuente puede cambiar ambos nombres de forma coherente y mantener la misma firma por posición.

`type_spec` se escribe con la gramática de [tipos externos](abi.md#formas-de-la-firma). `bank` y `view_name` identifican la vista en la frontera de la llamada. La vista `W0` de la primera entrada de `write` ocupa la parte baja de `X0`. El selector `W8` está fuera de la lista de argumentos. Para una firma que vuelve sin resultados se omiten las filas `OUT`.

Este formato mínimo de `Slots` describe parámetros y resultados transportados en una vista cada uno. Los casos de pila, valores partidos y retornos indirectos se detallan en la [ficha de transporte](transporte.md). Las tablas son metadatos del proveedor con claves compuestas. Una consulta `CELL` desde la fuente necesita una tabla publicada con clave simple.

Referencias de las ubicaciones · [AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst) · [Registros de entrada del núcleo](https://man7.org/linux/man-pages/man2/syscall.2.html) · [Tabla común de servicios](https://github.com/torvalds/linux/blob/master/scripts/syscall.tbl).
