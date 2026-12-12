# Capacidades y extensiones

[Índice](../README.md) · [Notación](gramatica.md) · [Perfil](rif.md)

El vocabulario de cada familia es común a todos los perfiles que la ofrecen. La sección `CONTRACT` permite ver las dependencias antes de leer el cuerpo del programa.

```text
SECTION CONTRACT
USE CONTRACT 1
REQUIRE FEATURE FLOAT
REQUIRE FEATURE VECTOR
```

```ebnf
capacidad = "STACK" | "FLOAT" | "VECTOR" | "ATOMIC" | "SYSTEM"
opcional = pila | flotante | vector | atomica | sistema
```

Cada familia usada se declara una vez con `REQUIRE FEATURE`. El perfil identifica los anchos y formatos disponibles. El conjunto básico admite declaraciones, series, tablas, transferencias escalares, enteros, bits, control y secuencias. Las cinco familias siguientes amplían ese conjunto.

## STACK

```text
PUSH REG total
POP IN REG total
```

```ebnf
pila = "PUSH" reg | "POP IN" reg
```

Ambas formas nombran un registro. El ancho se lee en su propiedad. El registro físico que actúa como puntero de pila pertenece al perfil.

## FLOAT

```text
DEFINE REG FOR ROLE FLOAT 0 AS valor
PROPERTY valor SIZE W
DEFINE REG FOR ROLE FLOAT 1 AS escala
PROPERTY escala SIZE W

SET REG 1.5 IN valor
SET REG 2.0 IN escala
FLOAT MULTIPLY REG valor BY REG escala
FLOAT CONVERT REG valor TO REG entero AS SIGNED ROUND TOWARD ZERO
```

```ebnf
flotante = "FLOAT" ( calculo_entre_registros | conversion_real )
calculo_entre_registros = "ADD" reg "TO" reg
    | "SUBTRACT" reg "FROM" reg
    | ( "MULTIPLY" | "DIVIDE" ) reg "BY" reg
conversion_real = "CONVERT" reg "TO" reg "AS" signo "ROUND" redondeo
redondeo = "TOWARD ZERO" | "TO NEAREST EVEN" | "TOWARD POSITIVE" | "TOWARD NEGATIVE"
```

El destino `entero` del ejemplo es un registro de trabajo declarado en el contexto. La forma de conversión indica el signo de la parte entera y el modo de redondeo. La familia también cubre los literales decimales de `SET SPACE` y `SET REG`. Las cadenas con un punto dentro de las comillas siguen siendo texto.

## VECTOR

```text
DEFINE REG FOR ROLE VECTOR 0 AS grupo
PROPERTY grupo LANES 4 OF W
DEFINE REG FOR ROLE VECTOR 1 AS base
PROPERTY base LANES 4 OF W

VECTOR LOAD SPACE muestras AT INDEX 0 IN REG grupo
VECTOR BROADCAST 1 IN REG base
VECTOR ADD REG base TO REG grupo AS UNSIGNED
VECTOR STORE REG grupo IN SPACE muestras AT INDEX 0
```

```ebnf
vector = "VECTOR" ( carga_vector | escritura_vector | difusion | calculo_vector | elemento_vector )
carga_vector = "LOAD" sitio "IN" reg
escritura_vector = "STORE" reg "IN" sitio
difusion = "BROADCAST" valor "IN" reg
calculo_vector = calculo_entre_registros "AS" ( signo | "FLOAT" )
elemento_vector = "EXTRACT LANE" natural "FROM" reg "IN" reg
    | "INSERT" reg "IN LANE" natural "OF" reg
```

`LANES 4 OF W` muestra cuatro elementos de 32 bits. El sitio de una transferencia vectorial identifica el primer elemento de la serie. Los canales se numeran desde cero. Una operación `AS FLOAT` pide también `REQUIRE FEATURE FLOAT`. El nombre físico de un banco vectorial solo se necesita en la forma por ID.

## ATOMIC

```text
ATOMIC LOAD SPACE turno IN REG actual ORDER ACQUIRE
ATOMIC ADD 1 TO SPACE contador ORDER RELAXED
ATOMIC STORE REG siguiente IN SPACE turno ORDER RELEASE
FENCE ORDER SEQUENTIAL
```

```ebnf
atomica = "ATOMIC" ( lectura_atomica | guardado_atomico | cambio_atomico ) | "FENCE ORDER" orden_barrera
lectura_atomica = "LOAD" ubicacion "IN" reg
    "ORDER" ( "RELAXED" | "ACQUIRE" | "SEQUENTIAL" )
guardado_atomico = "STORE" reg "IN" ubicacion
    "ORDER" ( "RELAXED" | "RELEASE" | "SEQUENTIAL" )
cambio_atomico = ( "ADD" valor "TO" ubicacion | "EXCHANGE" reg "WITH" ubicacion )
    "ORDER" ( "RELAXED" | orden_barrera )
ubicacion = sitio | memoria
orden_barrera = "ACQUIRE" | "RELEASE" | "ACQUIRE RELEASE" | "SEQUENTIAL"
```

El orden se escribe al final del acceso. Las cargas, escrituras y operaciones de lectura y modificación tienen listas de órdenes diferenciadas. `VOLATILE` y `ATOMIC` se escriben en formas distintas.

## SYSTEM

```text
NO OPERATION
READ SYSTEM REG "cycle_counter" IN REG marca
WRITE REG modo IN SYSTEM REG "control"
WAIT FOR INTERRUPT
HALT
```

```ebnf
sistema = "NO OPERATION"
    | "HALT"
    | "WAIT FOR INTERRUPT"
    | "READ SYSTEM REG" texto "IN" reg
    | "WRITE" reg "IN SYSTEM REG" texto
```

Los nombres entre comillas proceden del perfil. `HALT` designa una operación del destino. Para usar la interfaz de un entorno se declaran [servicios](sistemas.md) o [funciones externas](abi.md). La selección `USE SYSTEM` identifica un entorno de servicios y es independiente de `REQUIRE FEATURE SYSTEM`, que habilita las formas de hardware de esta sección.

## Extensiones con nombre

```text
SECTION CONTRACT
USE CONTRACT 1
REQUIRE EXTENSION "laboratorio.traza" VERSION 1

SECTION CODE
DEFINE REG FOR ROLE WORK 0 AS muestra
PROPERTY muestra SIZE W

SET REG 42 IN muestra
INVOKE "anotar" FROM EXTENSION "laboratorio.traza"
    WITH REG muestra
    WITH VALUE 7
END INVOKE
```

```ebnf
invocacion = "INVOKE" texto "FROM EXTENSION" texto fin
    { argumento } { resultado } "END INVOKE" fin
argumento = "WITH" ( reg | sitio | "VALUE" inmediato | "ADDRESS OF" sitio ) fin
resultado = "GIVING" reg fin
```

La primera cadena identifica la operación dentro de la extensión. La segunda debe coincidir con el nombre de `REQUIRE EXTENSION`. Las entradas se escriben antes de las salidas y mantienen el orden de la firma del perfil. Una operación puede tener varias líneas `GIVING REG`. El nombre `anotar` y la extensión del ejemplo son ficticios. La forma de invocación mantiene las palabras de cada proveedor fuera del vocabulario común.
