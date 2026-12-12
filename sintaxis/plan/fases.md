# Una configuración por destino

[Inicio](../../README.md) · [Ejemplos en archivos](../../ejemplos/README.md) · [Gramática](gramatica.md)

La unidad de trabajo es el **proyecto**. Una selección de destino alcanza a todos sus archivos fuente. El contrato da un significado estable a las palabras del programa. Los perfiles ofrecen los recursos necesarios para cumplirlo.

| Fase | Archivo de ejemplo | Responsabilidad |
| --- | --- | --- |
| `PhaseArchitecture` | [ArchIntegrity.flang](../../ejemplos/ArchIntegrity.flang) | Presentar las vistas, anchos, clases de operación y capacidades del procesador |
| `PhaseSystem` | [SystemIntegrity.flang](../../ejemplos/SystemIntegrity.flang) | Publicar servicios, bibliotecas y convenciones del entorno. Es opcional |
| `PhaseContract` | [Flat.flang](../../ejemplos/Flat.flang) | Seleccionar la versión fija del lenguaje, componer el destino y reunir las fuentes |

Las fases dan nombre a tres responsabilidades. El archivo raíz comienza por el contrato porque es el punto de lectura del proyecto. Las palabras `PHASE` e `IMPORT RIF` solo aparecen en archivos de configuración.

## PhaseContract

```text
PHASE CONTRACT
USE CONTRACT 1
IMPORT ARCHITECTURE "ArchIntegrity.flang"
IMPORT SYSTEM "SystemIntegrity.flang"

SOURCE "sumar.flang"
SOURCE "principal.flang"
```

`Flat.flang` selecciona una versión del contrato. La gramática y los anchos comunes pertenecen a esa versión. Cada perfil puede ampliar las capacidades disponibles mediante [extensiones con nombre](extensiones.md#extensiones-con-nombre). Cambiar de procesador conserva el significado de todas las formas comunes.

Cada ruta entre comillas se interpreta desde el archivo que la contiene. Un proyecto tiene una arquitectura, cero o un sistema y una o más fuentes. Cada ruta de fuente aparece una sola vez. El orden de `SOURCE` carece de significado para la visibilidad de las exportaciones. Los archivos de integridad son hojas de la composición. El proyecto identifica las fuentes explícitamente, sin búsquedas por nombre de archivo.

## PhaseArchitecture

```text
PHASE ARCHITECTURE
IMPORT RIF "perfiles/arm64.pack"
```

`IMPORT RIF` acepta una descripción `.rif` o un destino `.pack` que ofrezca el [perfil FlatLang](rif.md). Los dos formatos publican el mismo conjunto de datos para un mismo destino. La composición interna de fuentes y bibliotecas de RIF se queda en el perfil. Una tabla de registros aislada es insuficiente para declarar una arquitectura compatible.

Una regla propia del destino se puede asociar a una forma pública dentro de este archivo. La siguiente declaración ilustra el nombre del enlace, sin describir su implementación.

```text
PHASE ARCHITECTURE
IMPORT RIF "perfiles/micro32.rif"
BIND FORM "ADD IMMEDIATE TO REG" SIZE W TO RULE "sumarLiteral32"
```

`SIZE W` identifica una especialización de la suma con inmediato. `"sumarLiteral32"` pertenece al destino. Los programas siguen escribiendo `ADD 1 TO total`. El [catálogo de enlaces](enlaces.md) detalla los nombres estables y qué significa que falte una forma.

## PhaseSystem

```text
PHASE SYSTEM
USE INTERFACES FROM ARCHITECTURE

EXPOSE FUNCTION "puts" FROM "c" AS imprimir
EXPOSE SERVICE "write" AS escribir
```

`USE INTERFACES FROM ARCHITECTURE` toma el catálogo de interfaces publicado por el destino seleccionado. `EXPOSE` da nombres locales a funciones o servicios cuyas firmas ya figuran en ese catálogo. Todas las fuentes reciben estos nombres. Una sola declaración basta para usar `CALL imprimir WITH ADDRESS OF mensaje GIVING estado` en cualquier unidad.

Un entorno distribuido por separado puede seleccionar su propio proveedor.

```text
PHASE SYSTEM
IMPORT RIF "perfiles/entorno.pack"
USE ABI "aapcs64"
USE SYSTEM "linux"
EXPOSE SERVICE "write" AS escribir
```

La variante separada aporta las tablas de interfaz y presupone que sus vistas y anchos son compatibles con la arquitectura activa. Las claves de ABI y sistema son opcionales cuando el proveedor ya tiene valores predeterminados. Las funciones se identifican por biblioteca, símbolo y ABI. Los servicios se identifican por sistema y clave. `EXPOSE` requiere una firma completa y única.

## Bare metal

```text
PHASE CONTRACT
USE CONTRACT 1
IMPORT ARCHITECTURE "ArchIntegrity.flang"

SOURCE "sumar.flang"
SOURCE "placa.flang"
```

Al omitir `IMPORT SYSTEM` se prescinde del catálogo de servicios y de sus alias, incluso cuando el paquete de arquitectura también contiene esas tablas. Las secuencias del proyecto y las operaciones de hardware que admita el perfil siguen disponibles. Una ABI de funciones sin sistema operativo puede proceder de las tablas de arquitectura mediante una [importación externa explícita](abi.md). Un monitor de firmware que publica servicios puede elegirse como sistema.

Consulta [la comparación de los dos proyectos bare metal](../../ejemplos/README.md#cambiar-de-arquitectura) para ver el único cambio de configuración.

## Formas de los archivos

La entrada `archivo` es común a las unidades `.flang` y a su configuración. Una fuente empieza por `SECTION`. Un descriptor empieza por `PHASE`. El nombre `Flat.flang` es una convención de los ejemplos, de modo que varios proyectos pueden compartir las mismas fuentes.

```ebnf
archivo = proyecto | arquitectura | entorno | unidad
proyecto = "PHASE CONTRACT" fin "USE CONTRACT 1" fin
    "IMPORT ARCHITECTURE" ruta fin [ "IMPORT SYSTEM" ruta fin ]
    fuente { fuente }
fuente = "SOURCE" ruta fin
arquitectura = "PHASE ARCHITECTURE" fin proveedor { enlace_forma }
proveedor = "IMPORT RIF" ruta fin
entorno = "PHASE SYSTEM" fin origen_interfaces
    [ seleccion_abi ] [ seleccion_sistema ] { exposicion }
origen_interfaces = proveedor | "USE INTERFACES FROM ARCHITECTURE" fin
exposicion = "EXPOSE FUNCTION" texto "FROM" texto [ abi_local ] "AS" nombre fin
    | "EXPOSE SERVICE" texto "AS" nombre fin
ruta = texto
```

Las rutas de `SOURCE` y de integridad designan archivos `.flang` de la clase indicada. Las de `IMPORT RIF` terminan en `.rif` o `.pack`. Cada archivo de fase tiene una única cabecera. La forma `enlace_forma` está en [Enlaces](enlaces.md).

## Alcance y conflictos

| Decisión | Regla del proyecto |
| --- | --- |
| Versión | `USE CONTRACT 1` vive en la raíz. Una unidad con `SECTION CONTRACT` puede repetir la versión si coincide. |
| Contenido local | Cada fuente conserva sus espacios, constantes, registros, puntos y secuencias privadas. |
| Contenido compartido | `EXPORT SEQUENCE` publica una firma una vez. Los alias de `EXPOSE` y las secuencias exportadas son visibles en todas las fuentes. |
| Entrada | El proyecto ejecutable tiene un único cuerpo principal con instrucciones. Los demás archivos pueden limitarse a datos y secuencias. Un conjunto de biblioteca puede carecer de cuerpo principal. |
| Nombres repetidos | Dos exportaciones con el mismo nombre, un alias duplicado o un nombre local que oculte un vínculo del proyecto constituyen conflictos. La declaración que publica su propio nombre cuenta una vez. |
| Selección de una función | Primero se aplica `USING ABI` de esa declaración, luego `USE ABI` de su archivo y finalmente el valor del entorno o del proveedor. Una unidad que llama a un alias ya publicado conserva la firma original. |
| Selección de un servicio | El archivo de sistema fija el entorno del proyecto. La selección local de un servicio debe coincidir con ese entorno. |

Las muestras de una sola unidad del manual presuponen un perfil suministrado por quien las lee. Una unidad aislada con `USE SYSTEM` declara qué entorno necesita. En un proyecto, el archivo de fase satisface esa dependencia una sola vez. El [contrato](contrato.md) establece qué puede variar entre destinos.
