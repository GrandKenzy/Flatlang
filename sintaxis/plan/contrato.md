# El contrato de FlatLang

**Propuesta 1 · [Índice](../README.md)**

El contrato es la parte que se conserva al cambiar de máquina. La [fuente cotidiana](fuente.md) expresa valores, memoria y secuencias. El [proyecto](fases.md) selecciona el proveedor de arquitectura y, cuando hace falta, el entorno. La selección se comparte entre archivos.

La forma habitual de declarar el acumulador es `LOCAL W total WITH 0`. La duración del valor queda limitada al cuerpo que lo declara. El ancho permanece fijo en 32 bits. Una [directiva](rendimiento.md) puede exigir una propiedad del código final en los lugares donde ese coste importa.

## Cuándo especificar registros

Un programa puede pedir un registro de trabajo de 32 bits sin conocer el nombre de ningún registro físico. También puede nombrar un registro concreto cuando la elección forma parte del ejercicio.

```text
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W
```

El primer ejemplo admite perfiles con distintos mapas de registros. El siguiente exige que la vista `RAX` tenga el ID `0` en el banco predeterminado del perfil.

```text
DEFINE REG 0 RAX
PROPERTY RAX SIZE BW
```

En ambos casos la declaración de ancho se puede leer y comprobar por separado. La API del lenguaje consiste en el vocabulario, el orden de los operandos y las formas admitidas para cada clase de nombre.

## Límites del contrato

| Tema | FlatLang fija | Cada perfil declara |
| --- | --- | --- |
| Texto fuente | Palabras, mayúsculas, literales, comentarios y cierres | Nombres externos accesibles entre comillas |
| Tamaños | `LW`, `MW`, `W` y `BW` valen 8, 16, 32 y 64 bits | Ancho de `ADDRESS` y tamaños disponibles para cada uso |
| Registros | Forma por rol, forma por ID y propiedad de ancho | Bancos, vistas físicas y correspondencias de rol |
| Memoria | `SPACE`, índices por elemento y desplazamientos en bytes | Orden de bytes, alineaciones admitidas y secciones físicas |
| Control | `POINT`, `GOP`, `BRANCH`, `SEQUENCE`, `CALL` y `RETURN` | Recursos y convenciones que puede ofrecer el destino |
| Capacidades | Nombres y operandos de las familias comunes | Familias disponibles y extensiones propias con versión |
| Tablas | Consultas por columna, clave y valor literal | Nombres de tablas, columnas, filas y bloques publicados |
| Funciones externas | Firma ordenada, clases de operandos y tipos de retorno | Biblioteca, símbolos, convención de llamadas y transporte |
| Servicios | Nombre, firma, llamada y recepción de resultados | Sistema, clave de servicio, selector y representación de errores |

El programa portable depende de **capacidades declaradas**. Dos perfiles pueden compartir una fuente si ofrecen las vistas, los tamaños y las formas que esa fuente pide. La portabilidad de la escritura deja abierta la representación binaria de cada destino.

## Estabilidad del contrato

La versión 1 está en diseño. Al fijarla, una fuente válida conservará sus palabras, tamaños, orden de operandos, significado y dependencias declaradas. Una arquitectura nueva aporta [enlaces y capacidades](enlaces.md) al mismo contrato. Las extensiones usan su propio nombre y versión. Los perfiles pueden cambiar la codificación y la ubicación de los valores dentro de los límites que expresa la fuente. La revisión de un paquete de destino se identifica por separado de la versión del lenguaje.

## Tres decisiones que se ven en el texto

1. **Valor, ubicación y dirección se distinguen al leer.** `SET REG 7 IN total` contiene un inmediato. `LOAD SPACE contador IN REG total` nombra la memoria de origen. `LOAD ADDRESS OF SPACE contador IN REG puntero` pide una dirección.
2. **La lectura tiene un origen y la escritura tiene un destino.** `IN` introduce el destino de una transferencia. `TO`, `FROM`, `BY` y `WITH` siguen al verbo aritmético. En `SUBTRACT 2 FROM REG total` queda a la vista cuál es el minuendo.
3. **Cada bloque tiene un cierre reconocible.** `END SEQUENCE` delimita texto. `RETURN FROM SEQUENCE` expresa un retorno. `GOP` conserva su único operando, el nombre de un `POINT`.

## Versión y capacidades

```text
SECTION CONTRACT
USE CONTRACT 1
REQUIRE FEATURE VECTOR
REQUIRE EXTENSION "laboratorio.traza" VERSION 1
```

En las fuentes que ya empiezan por `SECTION DATA` o `SECTION CODE` se entiende el contrato 1 básico. La sección opcional `CONTRACT` permite declarar dependencias sin fijar un procesador. [DEFINE WIDTH](datos.md#anchos-con-nombre) permite nombrar un ancho exacto cuando el programa lo requiere. La selección del perfil es externa a la fuente.

Una revisión compatible conserva la escritura y las clases de operandos de cada forma existente. Un cambio de significado de `W`, del orden de `STORE` o de la clase de destino de `GOP` exigiría otra versión. Las extensiones usan un nombre entre comillas y una versión propia. Sus palabras quedan dentro de la forma [INVOKE](extensiones.md#extensiones-con-nombre).

## Cuando el programa sale de su propia unidad

El uso más sencillo de una biblioteca consiste en declarar una [función](abi.md) y escribir su llamada. El perfil puede proporcionar la ABI y el [sistema](sistemas.md) predeterminados. Una fuente que necesita una convención concreta puede indicar `USE ABI` para la unidad o `USING ABI` para una función. Para una dependencia de entorno existe `USE SYSTEM`. Los proyectos que solo usan el conjunto básico pueden omitir estas declaraciones.

Una posición de resultado en la firma representa un valor. Las [partes del transporte](transporte.md) permiten describir un valor dividido en varias ubicaciones sin cambiar el número de resultados que el programa nombra.

## Orden para revisar la propuesta

| Paso | Decisión de sintaxis | Ejemplo para comprobarla en papel |
| --- | --- | --- |
| 1 | Fijar la notación común y los anchos | `"Ken"` cabe en `W` con su cero final. `PROPERTY RAX SIZE W` es incompatible con la vista de 64 bits. |
| 2 | Cerrar los operandos de datos y registros | El mismo contador se escribe con un rol o con una vista concreta. |
| 3 | Fijar las interfaces y los destinos de control | Una secuencia se llama por nombre. Sus puntos internos se alcanzan por salto. |
| 4 | Revisar el contrato de perfiles | Dos descripciones de destino admiten el mismo contador con distintos IDs y tamaños de dirección. |
| 5 | Revisar cada familia opcional por separado | Un ejemplo vectorial declara `VECTOR`. Una operación específica identifica su extensión. |
| 6 | Distinguir firma lógica y ubicación física | Una dirección se pasa por valor como puntero. Un resultado ancho puede ir a `GIVING SPACE`. |
| 7 | Contrastar la unidad con el perfil | El [caso AArch64](perfil-interfaces.md) publica entradas y salidas para `puts` y `write`. |

Las formas nuevas están en este plan. De las reglas anteriores se conserva la escritura de [DEFINE](../define.md), [SET SPACE](../set.md), [TAG](../tag.md) y [GOP](../gop.md). La aclaración sobre [PROPERTY](registros.md) hace explícito que un ancho erróneo se rechaza.
