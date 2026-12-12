# SECTION

[Índice](README.md) · [Gramática de la unidad](plan/gramatica.md#secciones-y-orden)

El [descriptor del proyecto](plan/fases.md) selecciona la arquitectura y el entorno una vez. `SECTION` abre una sección hasta la cabecera siguiente o el final del archivo. El borrador del contrato 1 admite cada sección una vez, en el orden de la tabla. Una unidad contiene `DATA`, `CODE` o ambas.

| Sección | Qué se escribe dentro |
| --- | --- |
| `SECTION CONTRACT` | `USE CONTRACT 1`, anchos propios, capacidades, enlaces de tablas y selectores opcionales de ABI o sistema |
| `SECTION DATA` | Constantes, tablas, estructuras, espacios, valores iniciales y etiquetas |
| `SECTION CODE` | Registros y propiedades, importaciones y exportaciones, locales, entrada, cuerpo principal y secuencias |

`CONTRACT` es opcional para el conjunto básico. Cuando aparece, `USE CONTRACT 1` ocupa su primera línea de contenido. La sección física en la que termina cada dato o instrucción pertenece al [perfil](plan/rif.md).

## Ejemplo

```text
SECTION DATA
DEFINE SPACE W nombre
SET SPACE "Ken" IN nombre

SECTION CODE
DEFINE POINT mipunto
    GOP mipunto
```

`W` reserva 32 bits. Los bytes de `Ken` y el cero final ocupan todo el espacio. La etiqueta inferida de `nombre` es `str`. `GOP` salta al lugar etiquetado como `mipunto`.

Para añadir una interfaz externa se coloca su [importación](plan/abi.md) en `CODE` después de los registros. En un proyecto con [SystemIntegrity.flang](../ejemplos/SystemIntegrity.flang), las interfaces publicadas se pueden llamar por nombre en todas las fuentes. La unidad puede declarar su dependencia de entorno en `CONTRACT`.
