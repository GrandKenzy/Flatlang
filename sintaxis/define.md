# DEFINE

`DEFINE` introduce un nombre asociado a una ubicación de datos o de código.

## Reservar espacio

```text
SECTION DATA
DEFINE SPACE W nombre
```

`DEFINE SPACE <tamaño> <nombre>` reserva un espacio del tamaño indicado. Los tamaños son:

| Nombre | Significado | Bits | Bytes |
| --- | --- | ---: | ---: |
| `LW` | Little Word | 8 | 1 |
| `MW` | Middle Word | 16 | 2 |
| `W` | Word | 32 | 4 |
| `BW` | Big Word | 64 | 8 |

Los tamaños se expresan en **bits**. El ejemplo anterior `DEFINE SPACE 8 nombre` pretendía reservar 8 bits, no 8 bytes; con los nombres nuevos se escribe `DEFINE SPACE LW nombre`.

Cada `SPACE` comienza lleno de ceros. `DEFINE SPACE W nombre` crea cuatro bytes `00 00 00 00`. Una inicialización posterior mediante [SET SPACE](set.md) reemplaza los bytes correspondientes y los demás siguen en cero. No hace falta escribir `FILL 0`. La alineación y la dirección final quedan por definir. Una [etiqueta](tag.md) describe el espacio sin cambiar su tamaño ni sus bytes.

## Marcar un punto de código

```text
SECTION CODE
DEFINE POINT mipunto
```

`DEFINE POINT <nombre>` asocia el nombre con la posición de código que sigue. No reserva memoria de datos ni ejecuta una instrucción por sí solo. Puede usarse como destino de [GOP](gop.md).

Por ahora, `SPACE` se define en `SECTION DATA` y `POINT` en `SECTION CODE`. Un nombre no debe declararse dos veces en el mismo programa.
