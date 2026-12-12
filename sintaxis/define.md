# DEFINE

`DEFINE` introduce un nombre asociado a una ubicación de datos o de código.

## Reservar bytes

```text
SECTION DATA
DEFINE SPACE 8 nombre
```

`DEFINE SPACE <cantidad> <nombre>` reserva exactamente `cantidad` bytes consecutivos y da un nombre al comienzo del espacio. La cantidad se expresa en bytes, no en caracteres. Reservar espacio no añade un terminador de texto ni fija el contenido de sus bytes. La alineación y la dirección final quedan por especificar.

## Marcar un punto de código

```text
SECTION CODE
DEFINE POINT mipunto
```

`DEFINE POINT <nombre>` asocia el nombre con la posición de código que sigue. No reserva memoria de datos ni ejecuta una instrucción por sí solo. Puede usarse como destino de [GOP](gop.md).

Por ahora, `SPACE` se define en `SECTION DATA` y `POINT` en `SECTION CODE`. Un nombre no debe declararse dos veces en el mismo programa.
