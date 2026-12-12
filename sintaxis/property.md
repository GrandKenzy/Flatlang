# PROPERTY

[Índice](README.md) · [Ficha de registros](plan/registros.md)

`PROPERTY` indica la forma de la vista de registro. Sigue a `DEFINE REG` y repite el mismo nombre.

```text
SECTION CODE
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW
```

Si el perfil identifica `RAX` como una vista de 64 bits, `SIZE BW` coincide y `SIZE W` es un **error de ancho**. Para pedir la vista de 32 bits se nombra `EAX` con el ID que publique el perfil. Ambas vistas pueden pertenecer a la misma familia física.

| Forma | Lectura |
| --- | --- |
| `PROPERTY total SIZE W` | Entero de 32 bits cuando `total` tiene rol `WORK` |
| `PROPERTY cursor SIZE ADDRESS` | Ancho de una dirección del destino |
| `PROPERTY canal SIZE muestra12` | Ancho declarado con [DEFINE WIDTH](plan/datos.md#anchos-con-nombre) |
| `PROPERTY grupo LANES 4 OF W` | Cuatro elementos de 32 bits con la capacidad [VECTOR](plan/extensiones.md#vector) |

La declaración informa al compilador de la vista pedida. El contenido inicial se indica mediante [SET REG](set.md) o se recibe de una operación o de una interfaz.
