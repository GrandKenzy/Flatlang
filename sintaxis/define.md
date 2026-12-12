# DEFINE

[Índice](README.md) · [Gramática](plan/gramatica.md)

`DEFINE` asocia un nombre con un elemento del programa. La palabra siguiente identifica su clase. Una [fuente cotidiana](plan/fuente.md) puede declarar datos y secuencias sin elegir registros físicos.

| Forma | Sección | Referencia |
| --- | --- | --- |
| `DEFINE WIDTH muestra12 AS 12 BITS` | `CONTRACT` | [Anchos con nombre](plan/datos.md#anchos-con-nombre) |
| `DEFINE CONSTANT limite AS 8` | `DATA` | [Constantes](plan/tablas.md) |
| `DEFINE TABLE estados` … `END TABLE` | `DATA` | [Tablas](plan/tablas.md#una-tabla-en-la-fuente) |
| `DEFINE LAYOUT lectura SIZE 8 BYTES` … `END LAYOUT` | `DATA` | [Campos](plan/datos.md#estructuras-con-posiciones-explícitas) |
| `DEFINE SPACE W muestras WITH 3, 5, 8, 13` | `DATA` | [Serie con cantidad inferida](plan/datos.md#reserva-e-inicialización-en-una-línea) |
| `DEFINE SPACE saludo WITH "Ken"` | `DATA` | [Texto con el terminador incluido](plan/datos.md#reserva-e-inicialización-en-una-línea) |
| `DEFINE LAYOUT captura PACKED MSB FIRST` … `END LAYOUT` | `DATA` | [Empaquetado opcional](plan/datos.md#empaquetado-opcional) |
| `DEFINE SPACE W contador` | `DATA` | [Espacios](plan/datos.md) |
| `DEFINE REG FOR ROLE WORK 0 AS total` | `CODE` | [Registro por función](plan/registros.md#elegir-por-función) |
| `DEFINE REG 0 RAX` | `CODE` | [Vista por ID](plan/registros.md#elegir-por-id) |
| `DEFINE POINT inicio` | `CODE` | [Destino de salto](gop.md) |
| `DEFINE SEQUENCE acumular` … `END SEQUENCE` | `CODE` | [Secuencias](plan/sequence.md) |

## Reservar espacio

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
```

Los tamaños incorporados son `LW` (8 bits), `MW` (16), `W` (32) y `BW` (64). Cada espacio comienza lleno de ceros. `W` reserva cuatro bytes. [SET SPACE](set.md) indica el contenido inicial. `COUNT` cuenta elementos y `ALIGN` se expresa en bytes.

## Nombrar un registro y un punto

```text
SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW

DEFINE POINT mipunto
    GOP mipunto
```

El ID del registro depende del banco y del perfil. La vista de `RAX` de este ejemplo requiere [SIZE BW](property.md). El registro y el punto son declaraciones. `GOP` es la instrucción que salta al lugar señalado. Una [etiqueta de datos](tag.md) describe un espacio y carece de posición de código.
