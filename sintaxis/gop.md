# GOP (Go Point)

`GOP` salta a un lugar específico del código etiquetado con `DEFINE POINT`.

## Sintaxis

```text
SECTION CODE
DEFINE POINT mipunto
    GOP mipunto
```

`GOP <punto>` transfiere el control a la posición marcada por `DEFINE POINT <punto>`. El destino debe ser un punto de código del mismo cuerpo. La forma excluye registros, espacios de datos, etiquetas `TAG`, direcciones numéricas y nombres de secuencia.

Los [bloques de decisión e iteración](plan/fuente.md#series-y-decisiones) delimitan qué puntos se pueden alcanzar. El salto es incondicional. `GOP` no llama a una función, no conserva una dirección de retorno y no realiza ninguna otra operación del lenguaje. En el ejemplo, salta siempre a `mipunto` y forma un bucle infinito. Su codificación como instrucción dependerá del perfil de destino.

Para consultar las formas de salto condicional y de llamada, véanse [control y secuencias](plan/sequence.md) y [funciones externas](plan/abi.md). Véanse también [SECTION](section.md) y [DEFINE](define.md).
