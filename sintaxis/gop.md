# GOP

`GOP` transfiere el control a un punto de código. Es un salto incondicional.

## Sintaxis

```text
SECTION CODE
DEFINE POINT mipunto
    GOP mipunto
```

`GOP <punto>` continúa la ejecución en la posición marcada por `DEFINE POINT <punto>`. El destino debe existir en el código del programa. No guarda una dirección de retorno ni implica una llamada a función.

En el ejemplo, `GOP mipunto` vuelve a `mipunto` indefinidamente. La representación en instrucciones de máquina dependerá de la arquitectura de destino.

Véanse [SECTION](section.md) y [DEFINE](define.md).
