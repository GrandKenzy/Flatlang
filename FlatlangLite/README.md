# FlatLang V1

Prototipo en Python de un lenguaje para construir binarios con anchos exactos
en bits. El núcleo usa registros, arrays, buffers de bytes e índices explícitos
para facilitar su traslado a C.

Un proyecto contiene un manifiesto del linker y cuatro fuentes en el orden
DATA, CORE, ORCH y CODE. ORCH define tablas, reglas y puntos. CODE invoca reglas.
Las operaciones de V1 incluyen SLOT, los condicionales de slots e inmediatos,
PUT con conversiones LE/BE, REPLACE, los saltos a POINT y FERROR.

Para compilar el ejemplo se utiliza la CLI.

```powershell
python -B main.py example/linker -o salida.bin
```

Las fuentes se leen como UTF-8. Los strings de DATA representan caracteres
Latin-1 de 8 bits. La salida concatena los datos publicados por PUSH y los bits
de CODE. El último byte se completa con ceros cuando es necesario.

La [documentación del núcleo](core/README.md) describe la sintaxis implementada,
sus estructuras y las equivalencias previstas en C.

La suite completa utiliza unittest de la biblioteca estándar.

```powershell
python -B -m unittest discover -v
```

El [proyecto de referencia de V1](tests/fixtures/v1/linker) y sus
[resultados esperados](tests/fixtures/v1/expected.json) permiten comprobar la
compatibilidad de futuras implementaciones. La [guía de pruebas](tests/README.md)
explica cómo están organizados los casos.

La [guía de paquetes .fmem y LMEM](../Flatlang/FMEM.md) describe cómo compilar
tablas y cargarlas desde ORCH. Los paquetes son intercambiables con C.
