# FlatLang

**Borrador del contrato de sintaxis 1** · [Manual completo](sintaxis/README.md) · [Gramática](sintaxis/plan/gramatica.md) · [Ejemplos](sintaxis/plan/ejemplos.md)

FlatLang es una propuesta de lenguaje de bajo nivel con instrucciones descriptivas. Cada línea deja ver si el programa trabaja con un valor, una dirección, un registro o un espacio de memoria.

```text
SECTION DATA
DEFINE SPACE W contador
SET SPACE 1 IN contador

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS total
PROPERTY total SIZE W

DEFINE POINT inicio
    LOAD SPACE contador IN REG total
    ADD 1 TO REG total
    STORE REG total IN SPACE contador
    GOP inicio
```

El programa pide un registro de trabajo de 32 bits. El perfil de destino le asigna una vista física. Para elegirla directamente se puede escribir [DEFINE REG por ID](sintaxis/plan/registros.md#elegir-por-id).

## Por dónde empezar

| Objetivo | Lectura |
| --- | --- |
| Entender la parte fija del lenguaje | [Contrato](sintaxis/plan/contrato.md) y [orden de las secciones](sintaxis/plan/gramatica.md#secciones-y-orden) |
| Seguir datos y saltos | [Suma de cuatro muestras](sintaxis/plan/ejemplos.md#sumar-cuatro-muestras) |
| Declarar una biblioteca o publicar una secuencia | [Funciones y ABI](sintaxis/plan/abi.md) |
| Usar un servicio del entorno | [Ejemplo de escritura](sintaxis/plan/sistemas.md#escribir-tres-bytes-en-linux) |
| Describir una arquitectura | [Perfil RIF](sintaxis/plan/rif.md), [interfaces](sintaxis/plan/perfil-interfaces.md) y [transporte](sintaxis/plan/transporte.md) |
| Revisar una fuente o una firma | [Guía de revisión](sintaxis/plan/revision.md) |

El repositorio contiene la propuesta de sintaxis y ejemplos para su revisión. Los fragmentos de perfil son declaraciones ilustrativas. El alcance actual termina antes de la implementación del compilador y sus destinos.
