# Estructuras del prototipo

El núcleo usa registros con campos explícitos, arrays, bytes e índices enteros.
Las clases con `dataclass(slots=True)` describen futuros `struct`. Python sigue
gestionando la memoria de las listas y los strings durante el prototipo.

| Módulo | Responsabilidad |
| --- | --- |
| `program.py` | Registros de instrucciones, alternativas y patrones |
| `slots.py` | Compilar SLOT y condicionales a instrucciones con saltos |
| `conditions.py` | Validar bloques de consumo e inspección y resolver sus saltos |
| `execution.py` | Ejecutar instrucciones mediante un contador y una pila |
| `context.py` | Contexto de fila o inmediato, identificado por un código |
| `numbers.py`, `widths.py` | Enteros en arrays de bytes y resolución de anchos |
| `byteorder.py` | Emisión de bytes en orden LE o BE |
| `replacement.py`, `operands.py` | Reemplazar campos y resolver datos estáticos |
| `messages.py` | Leer mensajes literales de FERROR |
| `index.py` | Índice de strings a enteros con arrays y sondeo lineal |
| `rules.py`, `tables.py`, `data.py` | Almacenar registros y catálogos |
| `orchestrator.py`, `table_parser.py` | Leer ORCH y resolver referencias |
| `fmem_format.py`, `fmem_reader.py`, `fmem_writer.py`, `memory_loader.py` | Formato de paquetes y carga de LMEM |
| `core_parser.py`, `data_parser.py`, `code_parser.py` | Leer cada archivo fuente |
| `values.py`, `bits.py` | Convertir valores y almacenar bits empaquetados |
| `compiler.py`, `compilation.py` | Coordinar las fases y construir el resultado |

## Representación para C

- `BitBuffer` contiene bytes y una longitud exacta en bits. En C requiere un
  `uint8_t*`, una longitud y una capacidad de almacenamiento.
- `Program` contiene arrays de instrucciones, patrones, alternativas y slots.
  RULE y POINT contienen un programa. Las instrucciones guardan códigos
  numéricos e índices a esos arrays.
- `Instruction.argument` identifica un patrón, slot, tabla o columna según su
  código. En IFSLOT IMM contiene el ancho esperado. `column` identifica la
  columna comparada por IFSLOT. `target` es el índice de la siguiente
  instrucción cuando se toma un salto. `order` guarda un código numérico para
  el orden de bytes de PUT. `consume` indica si una condición avanza el operando.
  JUMP a un POINT referencia su índice en el catálogo.
- `SlotSpec.first` y `count` delimitan las alternativas en el array de
  `SlotChoice`. Cada alternativa referencia un punto por su índice.
- `ReplaceSpec` contiene el ancho, offset y origen de un reemplazo. El origen
  se identifica con un código y un índice a un patrón o columna, o al contexto
  IMM. `Program.replacements` almacena estos registros en un array.
- `Program.messages` contiene los mensajes literales. FERROR guarda el índice
  del mensaje y su línea de ORCH en un registro de instrucción.
- Tablas, filas y columnas conservan el orden de fuente. La ejecución guarda
  sus índices enteros. `-1` representa una referencia ausente.
- Las listas se trasladan a arrays con campos de longitud y capacidad. Los
  índices que usan `-1` requieren un tipo firmado o un sentinel explícito.

## Condicionales y contexto

El parser resuelve las etiquetas al cerrar ORCH y libera las líneas temporales
de las reglas. Los registros y buffers pertenecen al resultado de compilación.
Las tablas y los puntos permanecen estables mientras se ejecuta CODE.

`LMEM "ruta.fmem"` incorpora tablas precompiladas al catálogo de ORCH.
Sus filas son vistas de un bloque inmutable; los índices y patrones binarios
se leen del paquete. La [guía FMEM](../../Flatlang/FMEM.md) documenta generación,
rutas y formato compartido con C.

IFSLOT y ELIFSLOT comparan el siguiente operando con una columna. La primera
rama coincidente consume ese operando. ELSESLOT también consume uno. Si ninguna
rama coincide y no hay ELSESLOT, el operando queda para una operación posterior.

La ejecución usa una pila de registros `SlotContext` para restaurar el contexto
exterior al cerrar un condicional anidado. Su código distingue una fila, un
inmediato o la ausencia de contexto. Los saltos omiten las otras ramas.
PUT solo accede al contexto de la rama actual. ELSESLOT no proporciona campos.

## Inmediatos y orden de bytes

En ORCH se puede declarar una rama que acepte el siguiente operando numérico.

```flang
RULE numero:
    IFSLOT IMM ZERO16
        PUT ?value LE
    ENDIFSLOT
```

`ZERO16` debe estar definido en CORE con un patrón de 16 bits. También se
admiten patrones de ancho escritos directamente, como `00000000` para 8 bits.
Los anchos de IMM son 8/16/32/64/128… bits. Un ancho de 6 o de 24 bits se
rechaza al leer ORCH.

CODE puede escribir `numero 123`, `numero 0x7B` o `numero 0b1111011`.
Los inmediatos son enteros sin signo. Los números sin prefijo son decimales.
Su ancho natural empieza en 8 bits y crece por potencias de dos según el valor.
Los ceros iniciales del token no aumentan ese ancho.

Una rama IMM coincide cuando el token es un entero válido y su ancho natural
cabe en el declarado. Consume un operando y expone `?value`, completado a la
izquierda con ceros hasta el ancho declarado. Un valor que excede el ancho
deja el operando disponible para ELIFSLOT, ELSESLOT o un SLOT posterior.
ELIFSLOT también admite `IMM ancho`. Un operando pendiente al finalizar la
regla produce un error. Los valores nunca se truncan.

`PUT ?value` usa BE por defecto. `PUT ?value BE` escribe primero el byte más
significativo. `PUT ?value LE` escribe primero el menos significativo. Para
`0x1234` a 16 bits, BE produce `12 34` y LE produce `34 12`. A 32 bits, LE
produce `34 12 00 00`. La conversión conserva el valor capturado para PUT
posteriores.

LE y BE también se admiten en `PUT ?columna` dentro de una rama de tabla.
Ambas formas explícitas requieren que el patrón fuente contenga bytes completos.
La posición de salida puede estar a mitad de un byte. PUT sin orden explícito
conserva los patrones exactos de las tablas, incluso si contienen bits sueltos.
Una columna llamada `value` sigue siendo una columna normal en ese contexto.

`UnsignedNumber` guarda bytes significativos LE y el ancho natural. La lectura
decimal, hexadecimal y binaria usa multiplicaciones y acarreo por byte con
temporales que caben en 16 bits. DATA reutiliza esta conversión con su base
decimal habitual. El contexto IMM posee su buffer ajustado al ancho solicitado.
Al trasladarlo a C, ese buffer se libera al salir del contexto mediante ENDIFSLOT.

## Reemplazo de campos

REPLACE se escribe dentro de una RULE o POINT y modifica bits que esa instrucción
de CODE ya emitió.

```flang
RULE corregir:
    BYTE 0xFF
    REPLACE 1 0 0
```

La llamada `corregir` genera `01111111`, equivalente a `0x7F`.
La forma general es `REPLACE ancho offset dato`.

- El ancho es la longitud de un patrón literal o definición de CORE, igual que
  en los emisores. `1` o `0` representan un bit y `ZERO8` representa ocho.
  Se admite cualquier ancho positivo, incluidos los que atraviesan bytes.
- El offset es un entero decimal sin signo que cuenta bits desde cero, relativo
  al inicio de la instrucción CODE actual. Se almacena como metadato uint64.
  Se detecta su desbordamiento durante la lectura.
- El dato puede ser un patrón binario o hexadecimal, una definición de CORE,
  una reserva inicializada de DATA o un campo `?nombre` del contexto activo.
  Las definiciones de CORE tienen prioridad si comparten nombre con DATA.
- El dato debe tener exactamente el ancho declarado. `REPLACE ZERO8 0 0x00`
  reemplaza ocho bits y `REPLACE 1 0 0` reemplaza uno.

El reemplazo ocurre en el orden de ORCH. Su rango debe existir en ese momento
dentro de la instrucción actual. La longitud del buffer y sus bits exteriores
se conservan. Los SLOT y PUT previos de la misma regla también forman parte de
ese rango. Las instrucciones anteriores de CODE y los datos publicados por PUSH
permanecen fuera de su alcance.

Dentro de una rama de tabla, `REPLACE ancho offset ?columna` usa los bits o el
hexadecimal de la fila actual. Dentro de IMM, `REPLACE ancho offset ?value`
usa el valor capturado y ampliado, en su representación BE. El ancho debe
coincidir con el ancho de captura. Los campos dejan de estar disponibles al
salir de su contexto. Las conversiones LE/BE se indican en PUT.

Los operandos estáticos se resuelven al leer ORCH. El ancho de los campos
dinámicos y los límites del destino se comprueban antes de modificar el buffer.
`BitBuffer.replace_pattern` escribe mediante máscaras por bit y conserva una
copia de la fuente si comparte almacenamiento con el destino.

## Saltos a POINT

JUMP transfiere la ejecución del orquestador a un POINT y conserva el operando
pendiente. El destino puede estar declarado antes o después del origen.
Los nombres se resuelven al terminar de leer ORCH.

```flang
RULE elegir:
    JUMPIF $MiTabla.nombre
        JUMP Registro
    JUMPELIF IMM ZERO8
        JUMP Numero
    JUMPELSE
        JUMP NumeroGrande
    JUMPEND

POINT Registro:
    IFSLOT $MiTabla.nombre
        PUT ?opcode
    ENDIFSLOT

POINT Numero:
    IFSLOT IMM ZERO8
        PUT ?value
    ENDIFSLOT

POINT NumeroGrande:
    IFSLOT IMM ZERO16
        PUT ?value LE
    ENDIFSLOT
```

JUMPIF y JUMPELIF usan las condiciones `$tabla.columna` e `IMM ancho`.
Inspeccionan el siguiente operando y abren un contexto local. La primera rama
coincidente ejecuta su cuerpo. JUMPELSE cubre la alternativa restante y también
conserva el operando. Un operando ausente produce un error. JUMPEND cierra el
bloque y restaura el contexto exterior cuando se llega hasta él.

En el ejemplo, `elegir 123` llega a Numero con `123` pendiente. El IFSLOT del
destino lo consume y PUT emite `7B`. `elegir 4660` llega a NumeroGrande y
emite `34 12`.

JUMP abandona el resto del bloque de origen y sus contextos. El POINT destino
empieza con contexto local vacío y puede abrirlo mediante IFSLOT o JUMPIF.
Al terminar el destino, termina la instrucción actual de CODE. Un destino puede
ejecutar otro JUMP. Los operandos pendientes al terminar producen un error.
El origen de REPLACE permanece en el inicio de la instrucción CODE original.

Un POINT puede contener emisores, SLOT, condicionales, PUT, REPLACE, JUMP y FERROR.
Los POINT siguen necesitando una RULE para iniciar una instrucción CODE.
SLOT conserva su continuación y consume el nombre del punto. Después ejecuta
su lógica y continúa con las operaciones posteriores. Un JUMP dentro de esa
lógica abandona también la continuación del SLOT.

La ejecución usa índices de programas y una pila de registros SlotFrame para las
continuaciones de SLOT. Los JUMP cambian el programa activo y vacían esas
continuaciones. La pila de Python no crece con la cadena de puntos.
Se detectan ciclos que vuelven al mismo destino JUMP con el mismo operando
pendiente. Los ciclos que consumen operandos pueden continuar mientras exista
entrada que procesar.

## Errores explícitos

FERROR declara un error fatal dentro de una RULE o POINT.

```flang
RULE numero:
    IFSLOT IMM ZERO8
        PUT ?value
    ELSESLOT
        FERROR "Se esperaba un inmediato de hasta 8 bits"
    ENDIFSLOT
```

El mensaje se evalúa cuando la ejecución alcanza FERROR. Detiene la compilación
y conserva la salida anterior. Las ramas que no se ejecutan y las reglas sin
invocar pueden contener mensajes de error. La sintaxis del literal se valida
al leer ORCH.

El texto debe escribirse entre comillas dobles. Admite espacios, punto y coma,
porcentajes y los escapes `\"`, `\\`, `\n`, `\r` y `\t`.
Los mensajes son diagnósticos UTF-8 y permanecen fuera del binario generado.
El carácter NUL se rechaza para conservar el mensaje completo al imprimirlo
como string de C.

La API del núcleo lanza ForcedError, que contiene el mensaje y las líneas de
ORCH y CODE. La CLI imprime el diagnóstico mediante printf de la biblioteca C
del sistema, termina con código 1 y deja el binario de salida intacto.

El adaptador `../native_stdio.py` usa la función real de C mediante ctypes.
La impresión equivale a `printf("%s\n", mensaje)` con un formato fijo. Los
porcentajes del mensaje se imprimen literalmente. La salida va a stdout,
incluye la ubicación del error y termina con un salto de línea.
Al trasladar el compilador a C, el adaptador se sustituye por esa llamada directa.

## Índices

`StringIndex` usa arrays de claves y valores con direccionamiento abierto. Su
hash FNV-1a tiene 32 bits y desborda mediante una máscara explícita. La capacidad
es una potencia de dos y crece antes de alcanzar dos tercios de ocupación.
Una clave repetida conserva el primer valor.

Los índices de columnas se construyen al primer IFSLOT que las consulte. Las
tablas quedan estables al finalizar ORCH. Consultas repetidas reutilizan el
índice y las coincidencias duplicadas seleccionan la primera fila. La API
`select_equals` conserva todas las coincidencias y su orden de fuente.

El adaptador SQLite se conserva para la comparación de almacenamiento. Su
conexión depende de la biblioteca SQLite. El compilador usa el almacenamiento
nativo.
