# PROPERTY

`PROPERTY` declara una propiedad comprobable de un nombre definido en el programa.

## Tamaño de un registro

```text
SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW
```

`PROPERTY <registro> SIZE <tamaño>` declara el ancho con el que se usará el registro nombrado. `BW` significa 64 bits; `LW`, `MW` y `W` significan 8, 16 y 32 bits, respectivamente. Estos nombres de tamaño también se usan en [DEFINE SPACE](define.md).

El compilador comprueba que el registro existe en el perfil de destino y que el perfil admite el ancho indicado. `PROPERTY` describe el uso del registro; no aumenta su tamaño físico, no reserva bytes y no emite una instrucción. La combinación `DEFINE REG 0 RAX` con `SIZE BW` corresponde a la vista de 64 bits de `RAX` cuando el perfil de destino es AMD64.

Queda por concretar cómo se declaran otras vistas de un mismo registro físico, por ejemplo una vista de 32 bits relacionada con `RAX`. Hasta definirlo, este ejemplo no establece que `PROPERTY RAX SIZE W` sea un alias automático de `EAX`.

La palabra clave es `PROPERTY`.
