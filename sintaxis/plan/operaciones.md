# Aritmética, bits y comparaciones

[Índice](../README.md) · [Notación](gramatica.md) · [Saltos](sequence.md)

Las operaciones escalares nombran el destino del resultado. Se puede escribir `ADD muestra TO total` con dos [valores locales](fuente.md) o `ADD REG muestra TO REG total` para indicar registros concretos. Los literales, las constantes, los valores y los registros pueden ser operandos enteros. Los accesos a memoria se escriben en su propia línea.

## Aritmética entera

```text
ADD 1 TO REG total
SUBTRACT REG descuento FROM REG total
MULTIPLY REG total BY 4 AS UNSIGNED
DIVIDE REG total BY REG divisor AS UNSIGNED GIVING REMAINDER IN REG resto
NEGATE REG cambio
```

En la división, `total` ocupa el lugar del dividendo y del cociente. El destino del resto se escribe si se quiere nombrar ambos resultados. `SIGNED` y `UNSIGNED` declaran la interpretación de los operandos en las formas que la piden.

```ebnf
aritmetica = suma | resta | producto | division | "NEGATE" variable
suma = "ADD" valor "TO" variable
resta = "SUBTRACT" valor "FROM" variable
producto = "MULTIPLY" variable "BY" valor "AS" signo
division = "DIVIDE" variable "BY" valor "AS" signo [ "GIVING REMAINDER IN" variable ]
```

## Máscaras y campos de bits

```text
AND REG estado WITH 0x0F
OR REG estado WITH 0b1000
XOR REG estado WITH REG mascara
INVERT BITS IN REG estado
SHIFT REG estado RIGHT BY 2 AS UNSIGNED
ROTATE REG estado LEFT BY 1
EXTRACT 3 BITS FROM REG estado AT BIT 4 IN REG campo
INSERT 3 BITS FROM REG campo AT BIT 4 IN REG estado
```

`AT BIT 4` sitúa el campo dentro del registro de origen en `EXTRACT` y dentro del registro de destino en `INSERT`. El bit cero es el menos significativo del valor. Esta numeración es independiente del orden en que un perfil almacene los bytes. En la inserción se toman los bits bajos del registro fuente.

```ebnf
bits = mascara | "INVERT BITS IN" variable | desplazamiento | rotacion | campo_bits
mascara = ( "AND" | "OR" | "XOR" ) variable "WITH" valor
desplazamiento = "SHIFT" variable ( "LEFT BY" cantidad | "RIGHT BY" cantidad "AS" signo )
rotacion = "ROTATE" variable ( "LEFT" | "RIGHT" ) "BY" cantidad
cantidad = natural | variable
campo_bits = ( "EXTRACT" | "INSERT" ) positivo "BITS FROM" variable "AT BIT" natural "IN" variable
```

## Una comparación con dos usos

La misma condición puede figurar en una prueba con destino visible o en un salto condicional. Ambos ejemplos expresan todos sus operandos en la misma línea.

```text
TEST IF REG indice IS LESS THAN 4 AS UNSIGNED GIVING REG quedan
BRANCH TO POINT siguiente IF REG indice IS LESS THAN 4 AS UNSIGNED
```

```ebnf
prueba = "TEST IF" condicion "GIVING" variable
condicion = variable igualdad valor
    | variable relacion valor "AS" signo
    | "BIT" natural "OF" variable "IS" ( "SET" | "CLEAR" )
igualdad = "IS EQUAL TO" | "IS NOT EQUAL TO"
relacion = "IS LESS THAN"
    | "IS LESS THAN OR EQUAL TO"
    | "IS GREATER THAN"
    | "IS GREATER THAN OR EQUAL TO"
```

La igualdad de enteros y la prueba de un bit se pueden escribir sin signo. Las comparaciones de orden requieren `AS SIGNED` o `AS UNSIGNED`. Para consultar un único bit se puede escribir `BRANCH TO POINT listo IF BIT 2 OF REG estado IS SET`. Las palabras de la condición son comunes a los perfiles, incluso cuando sus procesadores usan mecanismos distintos para comparar.
