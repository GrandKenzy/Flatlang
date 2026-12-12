# Servicios del sistema

[Índice](../README.md) · [Firmas](abi.md#formas-de-la-firma) · [Perfil de interfaces](perfil-interfaces.md)

El programa elige un servicio por su nombre. El perfil de sistema describe su selector, las posiciones de argumentos y resultados y la forma de expresar errores. El mismo procesador puede tener varios entornos de ejecución.

| Para expresar… | Declaración | Uso |
| --- | --- | --- |
| Una secuencia de otra unidad FlatLang | `IMPORT SEQUENCE` | `CALL SEQUENCE` |
| Una función de una biblioteca | `IMPORT FUNCTION` | `CALL FUNCTION` |
| Un servicio del sistema o de un monitor de firmware | `IMPORT SERVICE` | `CALL SERVICE` |
| Una operación de hardware del perfil | `REQUIRE FEATURE SYSTEM` | Por ejemplo, `READ SYSTEM REG` |
| Una operación propia de una extensión | `REQUIRE EXTENSION` | `INVOKE` |

Cuando el [descriptor de sistema](fases.md#phasesystem) publica `escribir`, la llamada se puede escribir en una línea.

```text
CALL escribir WITH 1, ADDRESS OF mensaje, 3 GIVING escritos
```

El siguiente ejemplo desarrolla la firma completa en una unidad aislada.

## Escribir tres bytes en Linux

El ejemplo describe la interfaz directa de `write` en dos perfiles Linux de 64 bits. Ambos publican el nombre `"write"`. Se fija `"linux"` para documentar la dependencia. Cuando el perfil ya lo elige, se puede omitir la cabecera de contrato entera.

```text
SECTION CONTRACT
USE CONTRACT 1
USE SYSTEM "linux"

SECTION DATA
DEFINE SPACE LW mensaje COUNT 4
SET SPACE "Ken" IN mensaje
DEFINE SPACE BW respuesta

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS escritos
PROPERTY escritos SIZE BW

IMPORT SERVICE escribir AS "write"
    PARAMETER archivo AS UNSIGNED W
    PARAMETER datos AS ADDRESS TO LW FOR READ COUNTED BY cantidad
    PARAMETER cantidad AS UNSIGNED BW
    RESULT codigo AS SIGNED BW
END IMPORT

DEFINE POINT inicio
    CALL SERVICE escribir
        WITH VALUE 1
        WITH ADDRESS OF SPACE mensaje
        WITH VALUE 3
        GIVING REG escritos
    END CALL
    STORE REG escritos IN SPACE respuesta

DEFINE POINT espera
    GOP espera
```

El primer valor identifica la salida estándar. `mensaje` reserva cuatro bytes y la llamada pide escribir tres. El cero final pertenece a la cadena almacenada y queda fuera del intervalo solicitado. Una escritura puede ser parcial. `respuesta` conserva el resultado bruto, incluido un posible error. La muestra se limita a una llamada y deja visible el punto de espera.

## Forma y selección del entorno

```ebnf
seleccion_sistema = "USE SYSTEM" texto fin
servicio = "IMPORT SERVICE" nombre "AS" texto fin firma "END IMPORT" fin
```

`USE SYSTEM` aparece como máximo una vez en `SECTION CONTRACT`. En su ausencia se usa el sistema predeterminado del perfil. `AS` distingue el nombre local `escribir` de la clave pública `"write"`. La firma y el bloque [CALL](abi.md#escribir-la-llamada) se escriben igual que para una función.

Un servicio necesita un sistema que publique su clave y su firma. `USE ABI` selecciona la convención de funciones externas. Cada servicio lleva su propia convención en el perfil. Una función de biblioteca que también se llame `write` se declara con `IMPORT FUNCTION` y conserva el contrato de esa biblioteca.

En un destino sin servicios, la fuente puede usar solo datos, registros, operaciones y secuencias. Si el destino publica un monitor, `USE SYSTEM "monitor"` puede seleccionar esa interfaz. Para conservar una llamada al cambiar de entorno deben coincidir su clave, firma y acuerdo sobre resultados y errores.

## Qué cambia entre arquitecturas

La siguiente tabla se limita al servicio `write` de Linux nativo en x86-64 y AArch64. La columna de argumentos sigue el orden `archivo`, `datos`, `cantidad`. El primer argumento usa los 32 bits bajos de su portador.

| Perfil | Selector de servicio | Argumentos | Resultado bruto |
| --- | --- | --- | --- |
| x86-64 | `1` en `EAX` | `RDI`, `RSI`, `RDX` | `RAX` |
| AArch64 | `64` en `W8` | `X0`, `X1`, `X2` | `X0` |

El selector es información del perfil. El programa expresa los tres parámetros de `write`. La diferencia entre un entero de 32 bits y su registro portador de 64 bits se declara en el contrato de transporte. Las operaciones ordinarias de FlatLang conservan sus reglas de ancho.

### Retorno, error y fin de ejecución

Una firma con `RESULT` expone el valor según la interfaz contratada. En esta llamada directa, un fallo se expresa mediante un valor negativo. Para una interfaz con un código de estado separado se declaran dos resultados si la convención los ofrece. Una llamada cuyo servicio termina la ejecución puede declarar `NO RETURN`. `END CALL` cierra su escritura. La palabra [HALT](extensiones.md#system) designa una operación del procesador.

### Referencias del ejemplo

- [Linux man-pages, registros de las llamadas al sistema](https://man7.org/linux/man-pages/man2/syscall.2.html) y [contrato de escritura](https://man7.org/linux/man-pages/man2/write.2.html).
- [Firma de la llamada en el núcleo](https://github.com/torvalds/linux/blob/master/fs/read_write.c), [tabla x86-64](https://github.com/torvalds/linux/blob/master/arch/x86/entry/syscalls/syscall_64.tbl) y [tabla común](https://github.com/torvalds/linux/blob/master/scripts/syscall.tbl).
- [Arquitecturas que usan la tabla común](https://docs.kernel.org/process/adding-syscalls.html) y [resultado del servicio en arm64](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/syscall.h).
