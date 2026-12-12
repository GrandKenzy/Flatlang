# Tablas, constantes y configuración

[Índice](../README.md) · [Notación](gramatica.md) · [Perfil RIF](rif.md)

El mismo vocabulario permite describir una pequeña tabla local y consultar datos que publica un perfil. Las tablas y los bloques se nombran como metadatos. Para colocar un valor concreto en memoria se escribe `DEFINE SPACE` y su inicializador.

## Una tabla en la fuente

```text
SECTION DATA
DEFINE TABLE estados
    COLUMNS "clave" "codigo" "descripcion"
    ROW "libre" 0 "Disponible"
    ROW "lleno" 1 "Ocupado"
END TABLE

DEFINE CONSTANT ocupado AS CELL "codigo" OF TABLE estados WHERE "clave" IS "lleno"
DEFINE SPACE LW estado
SET SPACE CONSTANT ocupado IN estado
```

La primera columna identifica las filas. La cabecera fija los nombres y el número de celdas por fila. Cada fila ofrece un literal por columna. La forma `CELL` nombra primero la columna solicitada y después la clave de la fila. En el ejemplo la celda elegida contiene `1`. Las cadenas de una tabla son literales de metadatos. El cero final de una cadena en memoria se aplica al usar `SET SPACE`.

## Publicar datos desde un perfil

```text
SECTION CONTRACT
USE CONTRACT 1
USE CONFIG "address_size" FROM BLOCK "config" AS bits_direccion
USE TABLE "FlatLimits" AS limites

SECTION DATA
DEFINE CONSTANT maximo AS CELL "value" OF TABLE limites WHERE "key" IS "channels"
DEFINE SPACE W canales
SET SPACE CONSTANT maximo IN canales
DEFINE SPACE W ancho
SET SPACE CONFIG bits_direccion IN ancho
```

El alias tras `AS` pertenece al programa. Las comillas conservan la grafía externa. El ejemplo pide una entrada escalar y una tabla con una clave única. El [perfil de ejemplo](rif.md) publica ambos nombres. Una entrada repetida, como una lista de secciones, se puede exponer mediante filas con claves distintas.

## Formas

```ebnf
enlace = "USE CONFIG" texto "FROM BLOCK" texto "AS" nombre fin
    | "USE TABLE" texto "AS" nombre fin
definicion = "DEFINE CONSTANT" nombre "AS" dato fin
dato = literal | constante | "CONFIG" nombre | celda
celda = "CELL" texto "OF TABLE" nombre "WHERE" texto "IS" literal
tabla = "DEFINE TABLE" nombre fin columnas fila { fila } "END TABLE" fin
columnas = "COLUMNS" texto { texto } fin
fila = "ROW" literal { literal } fin
```

Las tablas importadas siguen el mismo contrato de clave que las locales. Un acceso escalar identifica una única celda. Los nombres de columnas son únicos dentro de la tabla. Las consultas están acotadas a las declaraciones e inicializadores de `DATA`. Una lectura de memoria en `CODE` se escribe con [LOAD](movimiento.md).

El programa será portable entre los perfiles que publiquen las claves que usa. Para que una tabla forme parte de la interfaz común, se acuerdan su nombre, las columnas y la clase de cada literal en el [contrato del perfil](rif.md#tablas-del-perfil).
