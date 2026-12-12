# Un cuerpo de código, tres selecciones de destino

[Manual](../sintaxis/README.md) · [Fases](../sintaxis/plan/fases.md) · [Formas de uso cotidiano](../sintaxis/plan/fuente.md)

Estos archivos `.flang` son **ejemplos de sintaxis**. Las rutas `perfiles/arm64.pack` y `perfiles/micro32.rif` representan proveedores que tendría que aportar el entorno. El repositorio contiene los descriptores y fuentes de ejemplo. Quedan pendientes los proveedores ejecutables y el compilador.

| Proyecto | Arquitectura | Sistema | Fuentes |
| --- | --- | --- | --- |
| [Flat.flang](Flat.flang) | [ArchIntegrity.flang](ArchIntegrity.flang) | [SystemIntegrity.flang](SystemIntegrity.flang) | [sumar.flang](sumar.flang) y [principal.flang](principal.flang) |
| [Bare.flang](Bare.flang) | [ArchIntegrity.flang](ArchIntegrity.flang) | Ausente | [sumar.flang](sumar.flang) y [placa.flang](placa.flang) |
| [Micro.flang](Micro.flang) | [MicroIntegrity.flang](MicroIntegrity.flang) | Ausente | [sumar.flang](sumar.flang) y [placa.flang](placa.flang) |

## Leer la secuencia compartida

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

Las cuatro muestras `3, 5, 8, 13` suman 29. Es el resultado esperado al leer el ejemplo. La versión con sistema pide mostrar `Suma correcta` al obtener ese valor. La de placa lo entrega al espacio `resultado` y señala un punto de espera.

## Cambiar de arquitectura

La diferencia completa entre los dos descriptores bare metal es la ruta de la arquitectura.

```diff
-IMPORT ARCHITECTURE "ArchIntegrity.flang"
+IMPORT ARCHITECTURE "MicroIntegrity.flang"
```

En ambos casos se requieren enteros `W`, acceso a la serie, suma, iteración, llamada o integración de la secuencia, almacenamiento y salto. El destino debe satisfacer `REQUIRE NO SPILLS` en la secuencia. El ejemplo ilustra portabilidad de la fuente bajo esas condiciones. Solo se declara `PREFER INLINE`, por lo que la integración de la llamada queda abierta.

El perfil de 64 bits presupone un mapa como el del [ejemplo de AArch64](../sintaxis/plan/perfil-interfaces.md) con las operaciones y recursos necesarios para estas fuentes. El perfil de 32 bits es didáctico. Para integrar otro destino se sigue la [ficha de enlaces](../sintaxis/plan/enlaces.md).
