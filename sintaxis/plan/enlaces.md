# Incorporar una arquitectura mediante su perfil

[Fases](fases.md) · [Tablas de RIF](rif.md) · [Contrato](contrato.md)

FlatLang acuerda **qué operación solicita la fuente**. La arquitectura publica una manera de expresarla en su destino. Una Rule propia del proveedor se puede llamar `sumarLiteral32` en un paquete y `incDato` en otro. El programador escribe `ADD 1 TO total` en ambos casos.

## Vocabulario compartido

| Forma que ve quien programa | Descripción que necesita el perfil |
| --- | --- |
| `LOCAL W total` | Recursos para un valor de 32 bits |
| `LOAD contador IN total` | Lectura de un espacio de ancho `W` |
| `ADD 1 TO total` | Suma con una entrada inmediata y un destino de trabajo |
| `ADD muestra TO total` | Suma de dos valores |
| `STORE total IN contador` | Escritura de un valor en un espacio de ancho `W` |
| `GOP espera` | Salto a un punto |
| `FOR EACH muestra IN datos` | Recorrido de elementos de la serie, con su ancho y su cantidad |
| `CALL sumar WITH muestras GIVING suma` | Firma de valores, vista de serie y posición del resultado |

Las cinco claves iniciales de [FlatForms](rif.md#familias-formas-y-extensiones) son `"LOAD SPACE IN REG"`, `"ADD IMMEDIATE TO REG"`, `"ADD REG TO REG"`, `"STORE REG IN SPACE"` y `"GOP POINT"`. Se conservan para que los perfiles puedan usar la terminología explícita de registros. Una forma del perfil se identifica por su clave y los anchos aplicables. Las formas compuestas, como una iteración o una llamada, pertenecen al contrato de la fuente. No se presupone que exista un opcode de procesador para cada línea.

## Especialización de una forma

```ebnf
enlace_forma = "BIND FORM" texto "SIZE" ancho_perfil "TO RULE" texto fin
ancho_perfil = "LW" | "MW" | "W" | "BW" | "ADDRESS" | positivo "BITS"
```

```text
PHASE ARCHITECTURE
IMPORT RIF "perfiles/micro32.rif"
BIND FORM "ADD IMMEDIATE TO REG" SIZE W TO RULE "sumarLiteral32"
BIND FORM "ADD REG TO REG" SIZE W TO RULE "sumarDos32"
```

Un perfil completo basta con `IMPORT RIF`. `BIND FORM` solo documenta una especialización para un ancho concreto. La clave de forma debe pertenecer al vocabulario del contrato o a una extensión identificada. El nombre de la Rule debe pertenecer al proveedor importado. La forma especializada tiene prioridad sobre el enlace general de la misma clave en `FlatForms`. Repetir la misma clave y ancho con dos Rules es un conflicto. `SIZE 32 BITS` y `SIZE W` describen el mismo ancho para esta comprobación.

En un enlace, `SIZE` expresa el ancho del dato de la operación. Un perfil puede declarar una forma general sin especialización cuando el dato carece de ancho, como un punto de salto. El ancho de un campo de codificación del procesador pertenece a la Rule. Un operando inmediato de una suma `W` puede tener límites propios en el destino.

## Qué debe aportar un nuevo paquete

| Frontera | Información del destino | Lugar previsto |
| --- | --- | --- |
| Geometría | Ancho de dirección, orden de bytes y de bits, secciones | `@block config` y `@block flatlang` |
| Recursos | Bancos, vistas, solapamientos y roles disponibles | `views` y `roles` |
| Operaciones | Formas que acepta el destino, restricciones de operandos y nombres de sus Rules | `forms`, `BIND FORM` y Rules del paquete |
| Capacidades | Familias opcionales y operaciones específicas del proveedor | `features` y `extensions` |
| Llamadas | Convenciones, registros utilizables, ubicaciones y efectos sobre el llamador | [Tablas de interfaz](perfil-interfaces.md) y [transporte](transporte.md) |
| Sistema | Bibliotecas y servicios del entorno seleccionado | [SystemIntegrity.flang](../../ejemplos/SystemIntegrity.flang) |

Una arquitectura nueva que pueda expresar las operaciones del contrato existente aporta su perfil, sus Rules y, si corresponde, las interfaces de su entorno. Una capacidad específica puede exponerse mediante [INVOKE](extensiones.md#extensiones-con-nombre). Las extensiones se identifican por nombre y versión. Si la operación necesita una categoría de valor o efecto que el contrato todavía no sabe expresar, esa parte requiere una extensión del vocabulario.

## Límites que deben quedar visibles

1. Una entrada general de tabla identifica una Rule. Su presencia por sí sola no prueba que admita cada ancho o inmediato.
2. Si un perfil carece de una forma directa, puede ofrecer una realización compuesta compatible con la misma operación. También se le aplican las [restricciones de coste](rendimiento.md).
3. Si falta una realización válida, el programa debe poder identificar la operación, el ancho y el destino que faltan. Cambiar de `W` a `BW` o quitar una garantía alteraría el contrato.
4. La tabla de cinco claves es un ejemplo de la interfaz de enlace. El inventario de realizaciones concretas de cada ISA, la producción de instrucciones y la evidencia del coste pertenecen al trabajo del proveedor y del compilador.

El [cambio entre los dos proyectos bare metal](../../ejemplos/README.md#cambiar-de-arquitectura) muestra precisamente qué archivo se sustituye. Las palabras `FOR EACH`, `TAKES` y `RETURN` mantienen la misma lectura en cada destino.
