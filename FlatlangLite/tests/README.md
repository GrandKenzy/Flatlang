# Pruebas de FlatLang V1

Desde la raíz del repositorio se ejecuta la suite completa con unittest.

```powershell
python -B -m unittest discover -s FlatlangLite -t FlatlangLite -v
```

Los casos están organizados por responsabilidad.

| Archivo | Cobertura |
| --- | --- |
| `../test_flatlang.py` | Linker, CORE, DATA, tablas, slots e índices |
| `../test_immediates.py` | Bases, anchos naturales, LE/BE y contextos |
| `../test_replace.py` | Reemplazos, límites, alias y aislamiento entre instrucciones |
| `../test_jumps.py` | Saltos, inspección, continuaciones, ciclos y cadenas profundas |
| `test_v1.py` | Proyecto completo, salida fija, repetibilidad y validación de fuentes |
| `test_cli.py` | Procesos de CLI, archivos temporales, códigos de salida y errores |
| `test_buffers.py` | Referencias independientes para bits y enteros |
| `test_ferror.py` | Errores explícitos, ramas y printf real de la biblioteca C |
| `test_memory.py` | LMEM, paquetes, rutas, índices, dependencias y salida fija de 119 bits |

El directorio `fixtures/v1` contiene los cinco archivos de un proyecto completo.
Ejercita tablas, capturas de inmediatos, conversiones, referencias a puntos
posteriores, REPLACE, SLOT y NLL. Incluye un string Latin-1 con punto y coma.
Las instrucciones producen tamaños que atraviesan límites de byte.

El archivo `expected.json` conserva una secuencia de CODE esperada de 65 bits,
24 bits de DATA y un binario de 89 bits almacenado en 12 bytes. Esos valores se
calculan a partir de las secuencias de bits especificadas, independientemente
del compilador.

Las pruebas de buffers contrastan los resultados con operaciones sobre strings
y enteros de Python. Las semillas de generación de casos son fijas. La referencia
permite comprobar alineaciones, acarreo, ampliaciones y reemplazos sin repetir
las máscaras o los algoritmos del núcleo.

La CLI se prueba mediante procesos separados sobre copias temporales del proyecto.
Se comprueba que preserve las fuentes y una salida previa cuando falla la
compilación, que rechace UTF-8 inválido y que detecte ciclos sin consumo.
Cada caso elimina sus archivos temporales al terminar.
