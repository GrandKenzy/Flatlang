# SECTION

`SECTION` abre una sección del programa. Las declaraciones que siguen pertenecen a esa sección hasta el siguiente `SECTION` o el final del archivo.

## Sintaxis

```text
SECTION DATA
SECTION CODE
```

## Reglas iniciales

- `SECTION DATA` contiene las reservas de espacio y sus valores iniciales. Una instrucción `SET` escrita aquí describe datos iniciales; no es una operación ejecutada al llegar a una línea del programa.
- `SECTION CODE` contiene puntos de salto e instrucciones ejecutables.
- En este primer ejemplo se escribe `DATA` antes de `CODE`. Quedan por definir el número permitido de secciones y su orden general.

## Ejemplo

```text
SECTION DATA
DEFINE SPACE 8 nombre
SET "Ken" IN nombre

SECTION CODE
DEFINE POINT mipunto
    GOP mipunto
```

Véanse [DEFINE](define.md), [SET](set.md) y [GOP](gop.md).
