# GOP (Go Point)

`GOP` salta a un lugar específico del código etiquetado con `DEFINE POINT`.

## Sintaxis

```text
SECTION CODE
DEFINE POINT mipunto
    GOP mipunto
```

`GOP <punto>` transfiere el control a la posición marcada por `DEFINE POINT <punto>`. El nombre de destino debe designar un punto de código existente; un registro, un espacio de datos, un `TAG` o una dirección numérica no son destinos de esta regla.

El salto es incondicional. `GOP` no llama a una función, no conserva una dirección de retorno y no realiza ninguna otra operación del lenguaje. En el ejemplo, salta siempre a `mipunto` y forma un bucle infinito. Su codificación como instrucción dependerá del perfil de destino.

Véanse [SECTION](section.md) y [DEFINE](define.md).
