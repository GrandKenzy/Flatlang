# SET

`SET SPACE` fija el valor inicial de un espacio reservado.

## Texto en un espacio

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
```

`SET SPACE "<texto>" IN <nombre>` convierte los caracteres del texto en valores numéricos de byte (en esta primera regla, mediante UTF-8), los coloca en orden desde el comienzo del espacio y añade un byte cero (`00`) al final. No guarda una longitud adicional ni requiere escribir `BYTES`.

En el ejemplo, `"Ken"` produce `4B 65 6E 00` en hexadecimal. Son cuatro bytes o 32 bits: caben exactamente en `W`. No caben en `LW` (8 bits) ni en `MW` (16 bits). Si el texto codificado más su cero final excede la capacidad, es un error.

Como [DEFINE](define.md) inicia el espacio con ceros, los bytes que queden después del terminador también permanecen en cero. Por ejemplo, `DEFINE SPACE BW nombre` seguido de `SET SPACE "Ken" IN nombre` deja `4B 65 6E 00 00 00 00 00`.

El compilador asigna automáticamente la [etiqueta](tag.md) `str` a un espacio inicializado con texto. `SET SPACE` en `SECTION DATA` describe una inicialización, no una escritura durante la ejecución. El uso de `SET SPACE` en código y el valor numérico resultante al leer varios bytes como entero dependerán de reglas posteriores sobre operaciones y orden de bytes.

Véase [SECTION](section.md).
