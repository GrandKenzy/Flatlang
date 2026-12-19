# FMEM versiones 1 y 2

El formato es independiente de punteros, alineación, `size_t` y structs nativos.
Todos los enteros son unsigned y little-endian. Los offsets son absolutos desde
el inicio del archivo. Las secciones pueden comenzar en offsets sin alinear.

## Cabecera: 64 bytes

| Offset | Tipo | Campo |
| ---: | --- | --- |
| 0 | 8 bytes | Firma `FLMEM\0\r\n` |
| 8 | uint32 | Versión 1 o 2 |
| 12 | uint32 | Flags: 0 |
| 16 | uint64 | Tamaño exacto del archivo |
| 24 | uint64 | Cantidad de tablas |
| 32 | uint64 | Cantidad de cadenas |
| 40 | uint64 | Directorio de cadenas: 64 |
| 48 | uint64 | Directorio de tablas: 64 + cantidad de cadenas × 32 |
| 56 | uint64 | Reservado: 0 |

Los directorios son contiguos; sus referencias al contenido deben apuntar
después del final de ambos directorios y permanecer dentro del archivo.

## Registro de cadena: 32 bytes

| Offset relativo | Tipo | Campo |
| ---: | --- | --- |
| 0 | uint64 | Offset del texto ASCII |
| 8 | uint64 | Longitud del texto, sin NUL |
| 16 | uint64 | Offset del payload binario; 0 para palabras |
| 24 | uint64 | Ancho en bits; `UINT64_MAX` para palabras |

El texto termina en NUL y no contiene NUL interiores. Los textos son nombres
válidos o literales binarios/hexadecimales de FlatLang. Los nombres de tablas y
columnas deben ser nombres válidos. Un literal almacena también sus bits MSB
primero, con ceros de relleno en el último byte. El payload debe coincidir con
su texto y ancho. Las palabras conservan su texto y no tienen payload.

## Registro de tabla

El directorio utiliza 48 bytes por tabla en V1 y 56 en V2. El lector determina
el tamaño por la versión antes de validar los offsets. Los primeros 48 bytes
son comunes a ambas versiones.

| Offset relativo | Tipo | Campo |
| ---: | --- | --- |
| 0 | uint64 | ID de cadena del nombre |
| 8 | uint64 | Cantidad de columnas, mayor que cero |
| 16 | uint64 | Cantidad de filas, puede ser cero |
| 24 | uint64 | Offset del array de IDs de nombres de columna |
| 32 | uint64 | Offset del array de IDs de celdas, por filas |
| 40 | uint64 | Offset de los descriptores de índices |
| 48 | uint64 | Solo V2. Permisos de la tabla, 0 para `@TABLE` o 1 para `@DTABLE` |

V1 implica solo lectura. V2 requiere al menos una tabla mutable y rechaza
bits de permisos desconocidos. Las demás secciones tienen el mismo formato
en ambas versiones. El ancho de cada celda mutable se obtiene del registro
de cadena inicial. Una palabra no tiene ancho binario y queda protegida.

Los permisos se aplican a la instancia en memoria de cada compilación. Los
datos internados del paquete nunca se modifican. Las escrituras independientes
de celdas con el mismo ID no afectan a otras filas ni tablas.

Los IDs de cadenas son índices desde cero en su directorio. Columnas y celdas
usan uint64; la celda `(fila, columna)` ocupa la posición
`fila × cantidad de columnas + columna`. Los nombres de columna son únicos
en una tabla. Los nombres de tabla son únicos en el catálogo completo.

## Índices preparados

Cada columna tiene un descriptor de 16 bytes: offset de buckets y capacidad,
ambos uint64. Los buckets son IDs de filas uint64. `UINT64_MAX` representa un
bucket vacío. Una tabla sin filas tiene capacidad cero. Una tabla con filas
usa una potencia de dos desde 8 y conserva al menos un bucket vacío.

La clave de un bucket es el texto de su celda en esa columna. Se usa FNV-1a
de 32 bits: valor inicial 2166136261, XOR con cada byte ASCII y multiplicación
por 16777619 módulo 2^32. El slot inicial es `hash & (capacidad - 1)` y las
colisiones avanzan de uno en uno, con la misma máscara. Las claves repetidas
conservan su primera fila. Todos los buckets deben ser alcanzables por sus
claves y todas las filas deben poder encontrar su primera coincidencia.

## Escritura determinista

Las tablas se recorren en orden de fuentes. Las cadenas se internan en su
primera aparición: nombre de tabla, columnas y celdas por filas, tabla a tabla.
Tras reservar los directorios, el escritor guarda por tabla los IDs de columnas,
IDs de celdas, descriptores de índices y buckets por columna. Después escribe
las cadenas en orden de ID, cada una seguida inmediatamente por su payload si
es un literal. No añade padding entre secciones.

Los índices comienzan vacíos. Al insertar una clave nueva se amplía capacidad
cuando `(cantidad + 1) × 3 >= capacidad × 2`; la capacidad pasa de cero a 8 y
luego se duplica. Al crecer, los buckets anteriores se reinsertan en orden de
slot. Las claves duplicadas no disparan crecimiento. Estas reglas permiten
que los escritores C y Python produzcan archivos byte por byte idénticos.
