# FlatLang V1

El repositorio contiene dos implementaciones del mismo lenguaje para construir
binarios con anchos exactos en bits:

- [Flatlang](Flatlang/README.md): implementación en C11, con CLI y biblioteca.
- [FlatlangLite](FlatlangLite/README.md): referencia original en Python y sus pruebas.

El manifiesto del linker conserva el orden `DATA`, `CORE`, `ORCH`, `CODE`.
La implementación en C genera los mismos bytes y conserva la longitud exacta
en bits al compararla con la referencia.

Desde esta carpeta, con CMake, Ninja y GCC disponibles:

```powershell
cmake -S Flatlang -B Flatlang/build -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release
cmake --build Flatlang/build --parallel
ctest --test-dir Flatlang/build --output-on-failure
.\Flatlang\build\flatlang.exe .\Flatlang\example\linker -o salida.bin
```

Python se utiliza para comparar las implementaciones durante las pruebas.
El ejecutable en C funciona sin Python.
