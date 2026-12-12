# SET

`SET` fija los bytes iniciales de un espacio reservado.

## Sintaxis inicial

```text
SECTION DATA
DEFINE SPACE 8 nombre
SET "Ken" IN nombre
```

`SET "<texto>" IN <nombre>` coloca los bytes del texto a partir del comienzo del espacio nombrado. En esta primera regla, el texto se codifica en UTF-8: `"Ken"` ocupa tres bytes (`4B 65 6E` en hexadecimal). No se agrega terminador nulo ni longitud oculta. El texto debe caber en el espacio reservado; si no cabe, es un error.

Los bytes restantes no reciben un valor por esta instrucción. En el ejemplo, los otros cinco bytes quedan sin especificar. Esta regla describe una **inicialización en `SECTION DATA`**, no una escritura durante la ejecución. El uso de `SET` en `SECTION CODE` se definirá aparte.

Véanse [SECTION](section.md) y [DEFINE](define.md).
