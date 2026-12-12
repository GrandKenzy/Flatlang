# Hacer visible el coste que importa

[Índice](../README.md) · [Valores locales](fuente.md) · [Enlaces con el destino](enlaces.md)

El objetivo es poder escribir un recorrido una sola vez y expresar qué costes son inaceptables para esa secuencia. Los nombres locales dejan margen al destino para utilizar sus registros. Las restricciones se escriben junto a la firma.

```text
DEFINE SEQUENCE incrementar
    TAKES dato AS W
    RETURNS W
    PREFER INLINE
    REQUIRE NO SPILLS
    REQUIRE NO CALLS

    LOCAL W valor
    COPY dato TO valor
    ADD 1 TO valor
    RETURN valor
END SEQUENCE
```

`COPY` expresa que el valor local se puede modificar sin alterar el parámetro. La sintaxis permite que ambos compartan una ubicación cuando sus usos lo admitan. El número de líneas de la fuente por sí solo no determina el número de instrucciones ni el tiempo de ejecución.

## Tres niveles de compromiso

| Escritura | Qué comunica | Si el destino carece de esa posibilidad |
| --- | --- | --- |
| `TAG "str" TO SPACE saludo` | Cómo se describe un dato | El dato conserva el tamaño y la representación declarados |
| `PREFER INLINE` | Conviene integrar el cuerpo en quien llama | Se admite conservar la llamada |
| `REQUIRE NO SPILLS` | Los temporales de la secuencia deben caber sin volcarlos a memoria por presión de registros | La garantía queda incumplida |
| `REQUIRE NO STACK` | La secuencia debe poder evitar el uso de pila que le corresponde | La garantía queda incumplida |
| `REQUIRE NO CALLS` | El cuerpo final debe quedar libre de llamadas salientes, incluidas las auxiliares | La garantía queda incumplida |

`TAG` describe los datos. Las palabras `PREFER` y `REQUIRE` pertenecen a la cabecera de la secuencia. Una garantía obligatoria exige evidencia del destino. Si falta esa evidencia, el contrato queda sin satisfacer y el diagnóstico identifica la secuencia y la cláusula. Estas son condiciones para la futura implementación.

```ebnf
directiva = "PREFER INLINE" fin
    | "REQUIRE NO" ( "SPILLS" | "STACK" | "CALLS" ) fin
```

Cada directiva puede aparecer una vez por secuencia, después de su interfaz y antes de los locales. Las directivas son independientes y se pueden combinar.

## Qué queda dentro de la garantía

- **SPILLS.** Incluye cualquier guardado temporal motivado por la falta de registros, incluso en un área auxiliar ajena a la pila. Una lectura de `datos` y una escritura solicitada con `STORE` siguen siendo accesos de la fuente.
- **STACK.** Incluye marcos, ajustes, guardados, restauraciones, argumentos y accesos a memoria de pila atribuibles al cuerpo. El mecanismo de entrada y retorno impuesto desde fuera por la ABI se identifica por separado. Un perfil que necesite pila para una operación del cuerpo debe poder señalarla.
- **CALLS.** Abarca llamadas salientes que permanezcan en el cuerpo, incluidas las que introduzca una forma del destino. Un salto local, un retorno y una llamada que se haya integrado por completo tienen tratamiento distinto de una llamada saliente. Esta cláusula por sí sola tampoco excluye una operación de sistema realizada directamente por el procesador.
- **INLINE.** Expresa una preferencia para los usos de la secuencia. Puede aumentar el tamaño del programa. Si el cuerpo queda integrado, los costes atribuibles a ese cuerpo siguen sujetos a sus cláusulas `REQUIRE`.

## Cómo comparar dos destinos

Para [sumar.flang](../../ejemplos/sumar.flang), los datos de interés son el ancho `W`, cuántos valores quedan vivos a la vez, las lecturas de las muestras, las salidas a memoria por falta de registros y las llamadas que permanezcan. En un perfil que necesite volcar el acumulador, `REQUIRE NO SPILLS` debe quedar señalado. En un perfil que conserve la llamada pero cumpla la garantía, `PREFER INLINE` permite esa decisión.

La comparación de velocidad requerirá código emitido y mediciones en cada destino. El contrato permite pedir propiedades concretas sin fijar una duración, un número universal de instrucciones ni una arquitectura favorita.
