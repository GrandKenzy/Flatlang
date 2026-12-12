# SET

[Índice](README.md) · [Inicializadores](plan/datos.md) · [Movimiento](plan/movimiento.md)

`IN` introduce el destino. `SET SPACE` describe datos iniciales. En `CODE` basta con `SET` para asignar un inmediato a un local o registro. Si la reserva ya incluye [WITH](plan/datos.md#reserva-e-inicialización-en-una-línea), su valor inicial se declara en la misma línea.

| Forma | Sección | Uso |
| --- | --- | --- |
| `SET SPACE "Ken" IN nombre` | `DATA` | Valor inicial de una reserva |
| `SET SPACE VALUES 3 5 8 IN datos` | `DATA` | Inicialización de una serie |
| `SET SPACE 5 IN datos AT INDEX 1` | `DATA` | Inicialización del segundo elemento |
| `SET 42 IN total` | `CODE` | Inmediato en un local o registro ya declarado |
| `SET REG 42 IN total` | `CODE` | Inmediato en un registro |

## Texto y terminador

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre
```

FlatLang representa el texto en UTF-8 y añade un byte `00`. `"Ken"` produce `4B 65 6E 00` en orden de memoria. Requiere cuatro bytes en total. Cabe en `W` y excede la capacidad de `LW` y `MW`. En `BW` quedan cuatro ceros adicionales porque [DEFINE SPACE](define.md) inicializa toda la reserva en cero.

La [etiqueta](tag.md) inferida para este literal es `str`. El perfil establece el orden de bytes de los enteros multibyte. El texto conserva el orden de sus bytes UTF-8.

## Registros y memoria

```text
SECTION DATA
DEFINE SPACE W contador

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W
SET REG 42 IN total
STORE REG total IN SPACE contador
```

`SET REG` admite un inmediato del ancho y clase correctos. En `CODE`, [STORE](plan/movimiento.md) expresa una escritura de memoria. Para pasar estos datos a otra unidad se puede mostrar por separado [el valor o su dirección](plan/movimiento.md#pasar-datos-a-una-interfaz).
