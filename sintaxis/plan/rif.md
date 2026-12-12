# Perfil de destino y enlace con RIF

[Índice](../README.md) · [Contrato](contrato.md) · [Ejemplos](ejemplos.md)

Esta ficha está dirigida a quien prepara [ArchIntegrity.flang](fases.md#phasearchitecture). El usuario del [programa](fuente.md) comparte el perfil del proyecto. Aquí se propone qué información necesita FlatLang para describir un destino. Se puede publicar usando bloques y tablas de RIF o con otro proveedor que conserve los mismos campos.

**Estado de la propuesta.** `@block config`, `@block linker`, los bloques genéricos y `@TABLE` son formas de RIF usadas como referencia. `@block flatlang`, las claves que contiene y los esquemas `Flat…` de esta página son propuestas de FlatLang. Los fragmentos muestran declaraciones de ejemplo. Un destino ensamblable requiere además las Rules correspondientes.

Las [tablas de interfaces](perfil-interfaces.md) amplían el perfil con bibliotecas, servicios y convenciones. La [ficha de transporte](transporte.md) muestra posiciones de pila, registros y punteros de retorno. Ambos documentos mantienen el bloque `@block abi` de RIF para las reubicaciones.

## Configuración del destino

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

@block linker:
    extension ".asm"
    search_path ""
@end
```

La unidad FlatLang conserva `SECTION CODE` y `SECTION DATA` aunque cambien los nombres físicos. `address_size` determina el ancho de `ADDRESS`. `word_size` describe al destino y `W` siempre representa 32 bits. `byte_order` y `bit_order` son propiedades distintas. La extensión del bloque `linker` se refiere a la entrada externa de RIF.

## Bloque de enlace propuesto

```rif
@block flatlang:
    contract 1
    code "text"
    data "data"
    default_bank "GENERAL"
    views "FlatViews"
    roles "FlatRoles"
    features "FlatFeatures"
    forms "FlatForms"
    extensions "FlatExtensions"
@end
```

`contract` indica la versión del vocabulario. `code` y `data` publican las secciones del destino. `default_bank` da contexto a `DEFINE REG 0 RAX`. `views` y `roles` nombran las tablas que describen los registros. `features`, `forms` y `extensions` son enlaces opcionales para ampliar la descripción. Una clave de tabla presente siempre designa una tabla publicada.

## Tablas del perfil

Cada fila siguiente describe una parte de la interfaz. Los nombres de las tablas se eligen en el bloque. Las columnas y las unidades se mantienen entre perfiles.

| Enlace | Identificación de una fila | Datos publicados |
| --- | --- | --- |
| `views` | `bank` y `view_name` | `reg_id` local, `family` física, `lanes` y `width_bits` por elemento |
| `roles` | `role_name`, `slot` y forma de la vista | `bank` y `view_name` |
| `features` | `feature_name` | `available`, booleano |
| `forms` | `form_name` | `rule_name`, nombre simbólico de una Rule del destino |
| `extensions` | `extension_name`, `version` y `operation_name` | `inputs` y `outputs` en el orden de la firma |

```rif
@TABLE FlatViews
| bank | reg_id | view_name | family | lanes | width_bits |
| "GENERAL" | 0 | "RAX" | "A" | 1 | 64 |
| "GENERAL" | 0 | "EAX" | "A" | 1 | 32 |
| "GENERAL" | 1 | "ECX" | "C" | 1 | 32 |
| "GENERAL" | 2 | "RDX" | "D" | 1 | 64 |
| "SIMD" | 0 | "V0" | "V0" | 4 | 32 |
@END

@TABLE FlatRoles
| role_name | slot | bank | view_name |
| "WORK" | 0 | "GENERAL" | "EAX" |
| "WORK" | 0 | "GENERAL" | "RAX" |
| "WORK" | 1 | "GENERAL" | "ECX" |
| "ADDRESS" | 0 | "GENERAL" | "RDX" |
| "VECTOR" | 0 | "SIMD" | "V0" |
@END
```

Este perfil didáctico usa nombres familiares y datos elegidos para el ejemplo. La pareja `lanes` y `width_bits` distingue las formas disponibles para un mismo rol. Una vista escalar lleva `lanes` igual a 1. Solo se admite una vista por rol, posición y forma. `RAX` y `EAX` pertenecen a la misma familia en este banco. Elegir `RAX` explícitamente obliga a declarar `BW` aunque haya otra vista para `W`.

## Familias, formas y extensiones

```rif
@TABLE FlatFeatures
| feature_name | available |
| "VECTOR" | true |
| "ATOMIC" | false |
@END

@TABLE FlatForms
| form_name | rule_name |
| "LOAD SPACE IN REG" | "readSlot" |
| "ADD IMMEDIATE TO REG" | "addLiteral" |
| "ADD REG TO REG" | "addRegister" |
| "STORE REG IN SPACE" | "writeSlot" |
| "GOP POINT" | "goLabel" |
@END

@TABLE FlatExtensions
| extension_name | version | operation_name | inputs | outputs |
| "laboratorio.traza" | 1 | "anotar" | "REG W,VALUE W" | "" |
@END
```

`FlatForms` ilustra **nombres de enlace**. La línea FlatLang `GOP vuelta` se identifica en esa tabla como `"GOP POINT"`. Las palabras entre comillas pertenecen a la tabla y nunca se añaden al programa. Los cinco enlaces muestran el alcance del ejemplo, con nombres de Rules ficticios. El catálogo de enlaces puede crecer sin cambiar la gramática del programa.

Cada firma de extensión enumera sus operandos separados por comas. Para las entradas se propone `REG`, `SPACE` o `VALUE` seguido de un tamaño, o `ADDRESS OF SPACE` para una dirección. Cada salida se expresa con `REG` seguido de un tamaño. Una cadena vacía describe una lista vacía. Véase [INVOKE](extensiones.md#extensiones-con-nombre).

## Datos que consulta el programa

```rif
@TABLE FlatLimits
| key | value |
| "channels" | 8 |
| "samples" | 64 |
@END
```

`FlatLimits` es una tabla de usuario elegida para el [ejemplo de consulta](tablas.md#publicar-datos-desde-un-perfil). Sus claves permanecen entre comillas. El perfil puede publicar tablas adicionales independientes del mapa de registros.

## Correspondencia con las formas de RIF

| Elemento del entorno RIF | Lugar previsto en FlatLang |
| --- | --- |
| `@block config` y `@block linker` | Configuración del destino y su entrada externa |
| `@block nombre:` … `@end` | Datos de perfil, con una clave y hasta dos valores por línea |
| `@TABLE Nombre` … `@END` | Cabecera y filas literales, todas con el mismo número de celdas entre barras |
| `@LOAD` y `@LIBRARY` | Composición del perfil a partir de fuentes y bibliotecas |
| `@RULE` | Vocabulario propio del destino que puede vincularse mediante nombres |
| `@block abi` y `@block relocations` | Datos de las referencias a símbolos y sus formatos en el destino |
| `@block flat_interfaces` (propuesta) | Convenciones de llamada, bibliotecas, servicios y posiciones de la firma |
| `@SUPPORT` y `@block variants` | Variantes de entrada del destino dentro de RIF |
| `.rif`, `.pack` y `.riflib` | Fuente de destino, destino empaquetado y biblioteca reutilizable |

Un nombre de perfil se mantiene separado del ID de una Rule, del ID de un registro y del índice de una fila. Así el programa conserva `WORK 0` aunque cambie el orden de las tablas. La revisión de RIF que se use podrá ofrecer estos datos por otra vía. Las palabras del programa se acuerdan en el [contrato](contrato.md).
