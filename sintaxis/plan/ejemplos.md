# Lectura de programas completos

[Índice](../README.md) · [Gramática](gramatica.md) · [Contrato](contrato.md)

Estos ejemplos son muestras de escritura para revisar el borrador. Los perfiles de la primera sección son ilustrativos. Para empezar con la escritura cotidiana, abre [los ejemplos del proyecto](../../ejemplos/README.md). Los siguientes casos muestran la elección explícita de registros.

## Un contador en dos perfiles

```text
SECTION DATA
DEFINE SPACE W contador
SET SPACE 1 IN contador

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W

DEFINE POINT inicio
    LOAD SPACE contador IN REG total
    ADD 1 TO REG total
    STORE REG total IN SPACE contador
    GOP inicio
```

| Dato del perfil | Perfil A | Perfil B |
| --- | --- | --- |
| `word_size` | 64 | 32 |
| `address_size` | 64 | 32 |
| `byte_order` | `little` | `big` |
| Secciones de código y datos | `text` y `data` | `programa` y `variables` |
| Banco predeterminado | `GENERAL` | `ENTEROS` |
| Vista para `WORK 0` de ancho `W` | `EAX`, ID 0 | `T3`, ID 3 |
| Tamaño de `contador` | 4 bytes | 4 bytes |
| Nombre en el programa | `total` | `total` |

El perfil A usa la [tabla de vistas de ejemplo](rif.md#tablas-del-perfil). Con B se conservan las mismas palabras en cada línea, incluida la declaración de tamaño. Estos son los datos correspondientes del segundo perfil.

```rif
@block config:
    section programa "rx"
    section variables "rw"
    default programa
    word_size 32
    address_size 32
    byte_order "big"
    bit_order "msb"
@end

@block flatlang:
    contract 1
    code "programa"
    data "variables"
    default_bank "ENTEROS"
    views "Vistas"
    roles "Funciones"
@end

@TABLE Vistas
| bank | reg_id | view_name | family | lanes | width_bits |
| "ENTEROS" | 3 | "T3" | "T3" | 1 | 32 |
@END

@TABLE Funciones
| role_name | slot | bank | view_name |
| "WORK" | 0 | "ENTEROS" | "T3" |
@END
```

Para fijar el registro en B, la pareja de declaraciones sería `DEFINE REG 3 T3` y `PROPERTY T3 SIZE W`. El resto de las líneas usaría `REG T3`. El perfil A no publica esa vista. Esto permite reconocer exactamente dónde la fuente pasa a depender del destino.

## Sumar cuatro muestras

La variante [por valores](../../ejemplos/sumar.flang) comparte la secuencia entre destinos. Aquí se muestran el índice, el registro temporal y los puntos de salto de forma explícita.

```text
SECTION CONTRACT
USE CONTRACT 1

SECTION DATA
DEFINE SPACE W muestras COUNT 4
SET SPACE VALUES 3 5 8 13 IN muestras
DEFINE SPACE W suma

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS indice
PROPERTY indice SIZE W
DEFINE REG FOR ROLE WORK 1 AS total
PROPERTY total SIZE W
DEFINE REG FOR ROLE WORK 2 AS dato
PROPERTY dato SIZE W

ENTRY POINT inicio
DEFINE POINT inicio
    SET REG 0 IN indice
    SET REG 0 IN total

DEFINE POINT siguiente
    CALL SEQUENCE acumular
    ADD 1 TO REG indice
    BRANCH TO POINT siguiente IF REG indice IS LESS THAN 4 AS UNSIGNED
    STORE REG total IN SPACE suma

DEFINE POINT espera
    GOP espera

DEFINE SEQUENCE acumular
    READS REG indice
    UPDATES REG total
    CLOBBERS REG dato
    LOAD SPACE muestras AT INDEX REG indice IN REG dato
    ADD REG dato TO REG total
    RETURN FROM SEQUENCE
END SEQUENCE
```

Este ejemplo requiere tres registros `WORK` de 32 bits. `muestras` es una serie de datos, `siguiente` un punto del cuerpo principal y `acumular` una secuencia. La condición pertenece a `BRANCH`. El único argumento de `GOP` es `espera`.

## Elegir el registro exacto

```text
SECTION DATA
DEFINE SPACE BW valor

SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW

DEFINE POINT inicio
    SET REG 42 IN RAX
    STORE REG RAX IN SPACE valor

DEFINE POINT espera
    GOP espera
```

El contrato escrito aquí exige la vista `RAX` del banco predeterminado con ID 0 y 64 bits. Para estudiar una arquitectura concreta, ambos datos están visibles en la fuente.

## Ejemplos de intercambio con el entorno

| Para seguir una llamada desde su declaración | Ejemplo |
| --- | --- |
| Enviar el texto `Ken` a una función de biblioteca | [Importar puts](abi.md#llamar-a-una-función-de-c) |
| Ofrecer una secuencia propia como símbolo externo | [Exportar flat_sum](abi.md#ofrecer-una-secuencia-a-otra-aplicación) |
| Indicar la longitud exacta de un búfer al sistema | [Escribir tres bytes](sistemas.md#escribir-tres-bytes-en-linux) |
| Recoger dos resultados de anchos distintos | [ABI didáctica de 32 bits](transporte.md#un-destino-sin-registros-de-64-bits) |

## Casos para revisar el contrato

Las primeras cinco filas se distinguen por la escritura o la clase del nombre. Las restantes necesitan además las declaraciones del programa o las capacidades del perfil.

| Forma a revisar | Motivo | Forma admisible en el contexto indicado |
| --- | --- | --- |
| `DEFINE SPACE 8 letra` | El tamaño tiene nombre | `DEFINE SPACE LW letra` |
| `SET "Ken" IN nombre` | Falta la clase de destino | `SET SPACE "Ken" IN nombre` |
| `GOP 512` | Se requiere un punto con nombre | `GOP espera` |
| `GOP acumular` | `acumular` es una secuencia | `CALL SEQUENCE acumular` |
| `RETURN FROM SEQUENCE` en el cuerpo principal | El retorno pertenece al bloque de secuencia | Dentro de `DEFINE SEQUENCE` y `END SEQUENCE` |
| `PROPERTY RAX SIZE W` en A | La vista mide 64 bits | `PROPERTY RAX SIZE BW` |
| `SET SPACE "Ken" IN corto` con `corto` de tamaño `MW` | El texto y su cero requieren cuatro bytes | Declarar `DEFINE SPACE W corto` |
| `DEFINE REG 0 RAX` en B | B carece de esa vista | Para el contador de 32 bits, `DEFINE REG FOR ROLE WORK 0 AS total` y `PROPERTY total SIZE W` |
| `VECTOR ADD` sin capacidad vectorial | La familia se debe declarar y el destino debe ofrecerla | `REQUIRE FEATURE VECTOR` con un perfil que publique las vistas necesarias |
