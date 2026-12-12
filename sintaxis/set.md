# SET

`SET` fija el valor inicial de un espacio reservado.

## Texto en un espacio

```text
SECTION DATA
DEFINE SPACE W nombre
SET "Ken" IN nombre
```

`SET "<texto>" IN <nombre>` convierte los caracteres del texto en valores numéricos de byte (en esta primera regla, mediante UTF-8), los coloca en orden desde el comienzo del espacio y añade un byte cero (`00`) al final. No guarda una longitud adicional.

En el ejemplo, `"Ken"` produce `4B 65 6E 00` en hexadecimal. Son cuatro bytes o 32 bits: caben exactamente en `W`. No caben en `LW` (8 bits) ni en `MW` (16 bits). Si el texto codificado más su cero final excede la capacidad, es un error.

Como [DEFINE](define.md) inicia el espacio con ceros, los bytes que queden después del terminador también permanecen en cero. Por ejemplo, `DEFINE SPACE BW nombre` seguido de `SET "Ken" IN nombre` deja `4B 65 6E 00 00 00 00 00`.

Esta regla describe una inicialización en `SECTION DATA`. El uso de `SET` durante la ejecución y el valor numérico resultante al leer varios bytes como entero dependerán de reglas posteriores sobre operaciones y orden de bytes.

Véase [SECTION](section.md).
