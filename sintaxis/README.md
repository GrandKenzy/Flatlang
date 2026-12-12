# Sintaxis de FlatLang

[Proyecto de ejemplo](../ejemplos/README.md) · [Uso cotidiano](plan/fuente.md) · [Fases](plan/fases.md) · [Gramática](plan/gramatica.md)

## Empieza por la fuente

```text
SECTION DATA
DEFINE SPACE W muestras WITH 3, 5, 8, 13
DEFINE SPACE mensaje WITH "Suma correcta"

SECTION CODE
LOCAL W suma
LOCAL W estado

CALL sumar WITH muestras GIVING suma
IF suma IS EQUAL TO 29
    CALL imprimir WITH ADDRESS OF mensaje GIVING estado
END IF
```

La secuencia [sumar](../ejemplos/sumar.flang) y la función [imprimir](../ejemplos/SystemIntegrity.flang) ya tienen una firma. El mismo vocabulario sirve para cambiar el destino sin redeclarar los registros en cada archivo. Para un acceso concreto se admiten [LOAD y STORE](plan/movimiento.md) y [vistas físicas](plan/registros.md).

## Elige por dónde seguir

| Quiero… | Referencia |
| --- | --- |
| Escribir un programa con locales, series, condiciones y llamadas | [Fuente](plan/fuente.md) |
| Configurar una arquitectura y, si corresponde, un sistema | [Las tres fases](plan/fases.md) |
| Expresar una preferencia o exigir una propiedad del código | [Rendimiento](plan/rendimiento.md) |
| Empaquetar campos de bits solo donde se necesitan | [PACKED](plan/datos.md#empaquetado-opcional) |
| Conectar un destino RIF al lenguaje | [Enlaces](plan/enlaces.md) |

## Fichas rápidas

[SECTION](section.md) · [DEFINE](define.md) · [PROPERTY](property.md) · [SET](set.md) · [TAG](tag.md) · [GOP](gop.md)

## Plan de sintaxis

El contrato 1 es un borrador. Describe cómo escribir declaraciones, operandos, instrucciones y bloques. El alcance se limita a la sintaxis.

| Para entender cómo se escribe… | Documento |
| --- | --- |
| La parte fija del lenguaje y lo que puede variar entre destinos | [Contrato](plan/contrato.md) |
| Una unidad completa, sus palabras, literales y secciones | [Gramática general](plan/gramatica.md) |
| Un espacio, una cadena, una serie de datos o una estructura con campos | [Datos y disposición en memoria](plan/datos.md) |
| Una constante, una tabla local o una consulta al perfil | [Tablas y configuración](plan/tablas.md) |
| Un registro por función o por ID, con su ancho | [Registros](plan/registros.md) |
| Un inmediato, una copia, una carga o una dirección | [Movimiento de datos](plan/movimiento.md) |
| Una operación entera, un desplazamiento o una comparación | [Operaciones](plan/operaciones.md) |
| Un punto, un salto, una secuencia y su interfaz | [Control y secuencias](plan/sequence.md) |
| Pila, flotantes, vectores, operaciones atómicas y operaciones propias del destino | [Capacidades y extensiones](plan/extensiones.md) |
| Una función de biblioteca, un símbolo exportado o una ABI explícita | [Funciones y ABI](plan/abi.md) |
| Una llamada al sistema o a un servicio de firmware | [Servicios](plan/sistemas.md) |
| Un perfil con bloques y tablas de RIF | [Perfil RIF](plan/rif.md) |
| El mapa de parámetros, resultados y selectores de servicio | [Tablas de interfaz](plan/perfil-interfaces.md) |
| Un argumento en pila, un valor dividido o un retorno por dirección | [Transporte de valores](plan/transporte.md) |
| Las reglas por palabra clave y los casos límite | [Guía de revisión](plan/revision.md) |
| Programas completos y ejemplos de formas rechazadas | [Ejemplos](plan/ejemplos.md) |

La selección de ABI y de sistema es opcional cuando el perfil ya las proporciona. Una llamada puede declarar la firma y dejar los detalles físicos en el destino.

Para estudiar los registros y saltos en detalle, lee [la variante con registros explícitos](plan/ejemplos.md#sumar-cuatro-muestras).
