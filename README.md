# FlatLang

Un lenguaje de bajo nivel para escribir **qué datos se mueven y qué operación se necesita**. Los detalles de cada procesador se declaran una vez por destino. La fuente puede elegir un registro concreto cuando vale la pena fijarlo.

[Manual de sintaxis](sintaxis/README.md) · [Ejemplos en archivos](ejemplos/README.md) · [Contrato 1](sintaxis/plan/contrato.md)

## Una misma secuencia para distintas máquinas

```text
SECTION CODE
EXPORT SEQUENCE sumar

DEFINE SEQUENCE sumar
    TAKES datos AS SERIES OF W
    RETURNS W
    PREFER INLINE
    REQUIRE NO SPILLS

    LOCAL W total WITH 0
    FOR EACH muestra IN datos
        ADD muestra TO total
    END FOR
    RETURN total
END SEQUENCE
```

`datos` aporta el ancho y la cantidad de muestras. El destino puede elegir dónde mantener `total`. `PREFER INLINE` expresa una preferencia. `REQUIRE NO SPILLS` pide una garantía sobre los temporales. Para una secuencia sin restricciones de rendimiento se omiten ambas líneas.

La unidad que la usa se ocupa de los datos y de la llamada.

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

## Tres fases, una configuración por proyecto

| Fase | Qué se escribe una vez |
| --- | --- |
| [PhaseArchitecture](ejemplos/ArchIntegrity.flang) | El proveedor de arquitectura, en fuente `.rif` o como `.pack` |
| [PhaseSystem](ejemplos/SystemIntegrity.flang) | Las funciones y servicios del entorno. Se puede omitir en bare metal. |
| [PhaseContract](ejemplos/Flat.flang) | La versión de FlatLang, los descriptores y las fuentes que forman el proyecto |

[Comparar los dos destinos bare metal](ejemplos/README.md#cambiar-de-arquitectura) · [Escribir un programa](sintaxis/plan/fuente.md) · [Publicar otra arquitectura](sintaxis/plan/enlaces.md) · [Trabajar con una ABI](sintaxis/plan/abi.md)

**Estado del proyecto.** Borrador de sintaxis. Los ejemplos ilustran el contrato propuesto. El compilador, los perfiles ejecutables y las mediciones de rendimiento quedan pendientes.
