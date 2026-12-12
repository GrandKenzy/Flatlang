# DEFINE

`DEFINE` introduce un nombre asociado a un espacio de datos, a un punto de código o a un registro del perfil de destino.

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

`DEFINE POINT <nombre>` asocia el nombre con la posición de código que sigue. No reserva memoria de datos ni ejecuta una instrucción por sí solo. El nombre es una etiqueta de salto para [GOP](gop.md); no es una etiqueta `TAG` de un espacio.

## Dar nombre a un registro del destino

```text
SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW
```

`DEFINE REG <id> <nombre>` vincula el nombre con el registro identificado por `id` en el **perfil de destino** seleccionado. En el ejemplo, el perfil debe identificar el registro `0` como `RAX`; otros perfiles pueden usar el mismo ID de otra manera. RIF permite que cada perfil defina sus registros y sus códigos: no hay un ID de registro universal impuesto por su núcleo.

`DEFINE REG` es una declaración del compilador: no crea un registro físico ni emite una instrucción. Un ID inexistente en el perfil es un error. [PROPERTY](property.md) declara el tamaño con el que se pretende usar ese registro y debe validarlo contra el perfil.

Por ahora, `SPACE` se declara en `SECTION DATA`, y `POINT` y `REG` en `SECTION CODE`. Un nombre no debe declararse dos veces en el mismo programa.
