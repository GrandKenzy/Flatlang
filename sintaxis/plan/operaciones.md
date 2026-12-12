# Aritmética, bits y comparaciones

[Índice](../README.md) · [Notación](gramatica.md) · [Saltos](sequence.md)

Las operaciones escalares nombran el registro que recibe el resultado. Los literales, las constantes y los registros pueden ser operandos enteros. Los accesos a memoria se escriben en su propia línea.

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
aritmetica = suma | resta | producto | division | "NEGATE" reg
suma = "ADD" valor "TO" reg
resta = "SUBTRACT" valor "FROM" reg
producto = "MULTIPLY" reg "BY" valor "AS" signo
division = "DIVIDE" reg "BY" valor "AS" signo [ "GIVING REMAINDER IN" reg ]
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
bits = mascara | "INVERT BITS IN" reg | desplazamiento | rotacion | campo_bits
mascara = ( "AND" | "OR" | "XOR" ) reg "WITH" valor
desplazamiento = "SHIFT" reg ( "LEFT BY" cantidad | "RIGHT BY" cantidad "AS" signo )
rotacion = "ROTATE" reg ( "LEFT" | "RIGHT" ) "BY" cantidad
cantidad = natural | reg
campo_bits = ( "EXTRACT" | "INSERT" ) positivo "BITS FROM" reg "AT BIT" natural "IN" reg
```

## Una comparación con dos usos

La misma condición puede figurar en una prueba con destino visible o en un salto condicional. Ambos ejemplos expresan todos sus operandos en la misma línea.

```text
TEST IF REG indice IS LESS THAN 4 AS UNSIGNED GIVING REG quedan
BRANCH TO POINT siguiente IF REG indice IS LESS THAN 4 AS UNSIGNED
```

```ebnf
prueba = "TEST IF" condicion "GIVING" reg
condicion = reg igualdad valor
    | reg relacion valor "AS" signo
    | "BIT" natural "OF" reg "IS" ( "SET"
    | "CLEAR" )
igualdad = "IS EQUAL TO" | "IS NOT EQUAL TO"
relacion = "IS LESS THAN"
    | "IS LESS THAN OR EQUAL TO"
    | "IS GREATER THAN"
    | "IS GREATER THAN OR EQUAL TO"
```

La igualdad de enteros y la prueba de un bit se pueden escribir sin signo. Las comparaciones de orden requieren `AS SIGNED` o `AS UNSIGNED`. Para consultar un único bit se puede escribir `BRANCH TO POINT listo IF BIT 2 OF REG estado IS SET`. Las palabras de la condición son comunes a los perfiles, incluso cuando sus procesadores usan mecanismos distintos para comparar.
