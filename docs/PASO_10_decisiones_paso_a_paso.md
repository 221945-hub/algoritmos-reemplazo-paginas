# PASO 10: Decisiones de reemplazo paso a paso

> **Estado:** ✅ Completado con **68/68 pruebas superadas** (V1 a V11).
>
> **Archivos nuevos:** `src/test_eventos.c` y este documento.
>
> **Motor y validación:** `src/comun.h`, `src/comun.c`, `src/algoritmos/*.c`, `src/web/api_web.c`, `src/Makefile` y `tests/validar.py`.

## Objetivo

Poder explicar **por qué salió una página y qué ocurrió antes de cargar la siguiente**. Por ejemplo, en T27 de WSClock se pide leer la página 2 y hay una escritura en disco. Al recorrer el paso se ve cuándo se guardó la página 3 y por qué ya estaba limpia al salir.

---

## 10.1 Qué registra el motor en C

En el [Paso 7](PASO_07_simulador_web.md) la web ya mostraba los marcos al terminar cada referencia. Ahora cada algoritmo registra también las acciones que ejecuta durante la decisión. Una referencia ocupa **un paso** y puede generar **varios eventos**.

| Dato de `Paso` | Qué permite consultar |
|---|---|
| `eventos` y `num_eventos` | La secuencia de acciones, con el marco, la página y los valores anteriores y posteriores que correspondan. |
| `estado` | Los datos de cada marco al terminar el paso, incluido el resultado del tic de Aging. |
| `puntero` | La posición final en FIFO, Reloj, Reloj Mejorado y WSClock. |
| `escrituras_acum` | Las escrituras en disco desde T1 hasta el paso actual, inclusive. |

Cada paso admite **64 eventos**. Incluso con 8 marcos y 4 pasadas de Reloj Mejorado hay espacio para registrar las revisiones, la víctima, la escritura y la carga. Si se alcanza el límite y se intenta agregar otro evento, el motor activa `desborde_eventos` y evita escribir fuera del arreglo.

### Estado por marco

| Campo | Algoritmos y significado |
|---|---|
| R | Bit de referencia en Reloj, NRU, Reloj Mejorado, Aging, Working Set y WSClock. En Aging queda en 0 tras el tic. |
| M | Bit de página modificada en los 12 algoritmos. Sale de la marca común `sucio`. |
| Tiempo | Último uso en LRU y tiempo de último uso (TUU) en Working Set y WSClock. |
| Frecuencia | Número de accesos desde la carga en LFU y MFU. |
| Llegada | Paso en que entró la página en FIFO, NRU, LFU y MFU. |
| Registro | Valor del registro de envejecimiento después del desplazamiento en Aging. |
| Próximo | Siguiente paso en que se usará la página en Óptimo. El 0 indica que nunca se volverá a usar. |

El motor registra las comparaciones dentro de los mismos bucles que eligen la víctima. Así conserva el orden de visita, los empates y los cambios de bits que ya no se ven en el estado final. El código común registra aciertos, marcos libres, escrituras de salida y cargas. **JavaScript lee esos datos y dibuja la decisión**. Por ejemplo, para señalar la víctima toma el marco del evento `VICTIMA`, sin repetir la búsqueda en el navegador.

### Funciones nuevas de `api_web.c`

| Función | Uso |
|---|---|
| `web_num_eventos(paso)` | Cantidad de eventos de la referencia. |
| `web_evento(paso, j, campo)` | Tipo, marco, página, R/M/tiempo antes y después, valor, límite, puntero antes y después y empate. |
| `web_estado(paso, campo, marco)` | Estado final del marco. |
| `web_puntero(paso)` | Posición final del puntero. |
| `web_escrituras_acum(paso)` | Total de escrituras en disco hasta ese paso. |
| `web_parametro(id)` | Ventanas de Working Set y WSClock, período del reloj, bits de Aging y semilla de Aleatorio. |

La API cuenta pasos, eventos y marcos desde 0. En pantalla, el paso 0 es **T1** y el marco 0 es **M1**. Los tiempos, las llegadas y los próximos usos se expresan desde 1. El valor −1 indica un índice inválido o un dato que no corresponde. En un marco vacío todos los campos de estado valen −1.

## 10.2 Los 16 tipos de evento

El número identifica el tipo. El orden de ejecución lo da la posición del evento en la lista.

| N.º | Evento | Qué ocurrió |
|---|---|---|
| 1 | `ACIERTO` | Se encontró la página. Se registran los cambios de R, M y tiempo que correspondan, y la frecuencia nueva en LFU/MFU. |
| 2 | `MARCO_LIBRE` | Se eligió un marco vacío para la carga. |
| 3 | `LIMPIEZA_R` | Al inicio del paso, la interrupción periódica de NRU o Working Set pone R en 0 en cada marco ocupado. |
| 4 | `PASADA` | Reloj Mejorado inicia una pasada. El valor indica su número y el límite indica si busca (0,0) o (0,1), con códigos 1 y 2. |
| 5 | `SEGUNDA_OPORTUNIDAD` | Reloj o WSClock pone R de 1 a 0 y avanza la manecilla. WSClock también actualiza el TUU. |
| 6 | `EN_VENTANA` | WSClock encuentra R = 0 y edad ≤ τ. Registra la edad y τ y avanza. |
| 7 | `ESCRITURA_PROGRAMADA` | WSClock encuentra una página vieja y sucia. Cuenta la escritura, cambia M de 1 a 0 y avanza. |
| 8 | `REVISADO` | El marco no cumple la condición de la pasada de Reloj Mejorado o de la búsqueda de respaldo de WSClock. Se registran R y M. |
| 9 | `COMPARA` | Se examina la llegada, el próximo uso, el último uso, la clase, la frecuencia, el registro o la edad. El límite recoge la llegada para desempatar o τ en Working Set. |
| 10 | `REFRESCA_TUU` | Working Set encuentra R = 1 y actualiza el TUU al tiempo actual. |
| 11 | `AZAR` | Aleatorio registra el número generado, la cantidad de marcos y el marco elegido. |
| 12 | `VICTIMA` | Se identifica la página que saldrá, su marco, el motivo y el estado con que se decidió. |
| 13 | `ESCRITURA_SALIDA` | La víctima todavía estaba sucia. Se guarda en disco y M pasa de 1 a 0 antes de reutilizar el marco. |
| 14 | `CARGA` | Entra la página solicitada. Se registran sus datos iniciales y el movimiento del puntero cuando corresponde. |
| 15 | `TIC_AGING` | Al final del paso, cada marco ocupado desplaza su registro, inserta R por la izquierda y deja R en 0. |
| 16 | `VUELTA_SIN_VICTIMA` | WSClock completó una vuelta y empieza la búsqueda de respaldo. |

## 10.3 Los 18 motivos de elección de víctima

En `VICTIMA`, el campo `valor` contiene el código de motivo. El campo `limite` guarda el valor decisivo cuando lo hay. El campo `empate` vale 1 si hubo empate en el criterio principal, 0 si la elección fue directa y −1 fuera de este evento.

| Código | Algoritmo | Por qué se eligió ese marco |
|---|---|---|
| 1 | FIFO | Contiene la página que llegó primero. |
| 2 | Óptimo | Su próximo uso es el más lejano. |
| 3 | Óptimo | La página nunca se vuelve a usar. |
| 4 | LRU | Su último uso es el menos reciente. |
| 5 | Reloj | La manecilla encontró R = 0. |
| 6 | NRU | Tiene la clase más baja, calculada como 2 × R + M. |
| 7 | LFU | Tiene la menor frecuencia. |
| 8 | MFU | Tiene la mayor frecuencia. |
| 9 | Reloj Mejorado | Cumple (R, M) = (0, 0). |
| 10 | Reloj Mejorado | Cumple (R, M) = (0, 1). |
| 11 | Aging | Tiene el menor registro de envejecimiento. |
| 12 | Working Set | Es el primer marco con R = 0 y edad mayor que τ. |
| 13 | Working Set | Entre los marcos con R = 0, tiene la mayor edad dentro de la ventana. |
| 14 | Working Set | Todos tienen R = 1. Se elige M1. |
| 15 | WSClock | La página es vieja y está limpia. |
| 16 | WSClock | En el respaldo, es el primer marco con R = 0 y M = 0 desde la manecilla. |
| 17 | WSClock | El respaldo agotó la búsqueda de una página limpia y eligió el marco bajo la manecilla. |
| 18 | Aleatorio | El resto de dividir el número generado entre la cantidad de marcos dio ese índice. |

## 10.4 Cómo leer la vista paso a paso

- **Matriz.** T1 es la primera referencia. A significa acierto y F, fallo. L y E indican si el proceso pidió una lectura o una escritura. La consola y los CSV conservan **H/F** para el resultado y **R/W** para la operación.
- **Tarjetas de los marcos.** La página, los bits R y M y los contadores se leen por separado. M1 identifica el primer marco. En cambio, M = 1 indica que la página está modificada.
- **Reloj.** La manecilla señala la posición del puntero. En WSClock, la tabla **«Recorrido de la manecilla»** permite seguir el orden de visita y la acción tomada en cada marco.
- **Microacciones.** Usa **◀ detalle** y **detalle ▶** o las teclas **↑** y **↓** para retroceder y avanzar dentro de la misma referencia. Con **←** y **→** cambias de referencia.
- **Escrituras acumuladas.** El contador suma las escrituras programadas y las de salida. Una operación E del proceso puede dejar la página sucia y producir una escritura en disco varios pasos después.
- **Enlace directo.** Añade `detalle=N` a la URL para abrir una microacción concreta. Por ejemplo, [WSClock con 3 marcos en T27](http://localhost:8000/?alg=11&marcos=3&paso=27&detalle=1) usa `?alg=11&marcos=3&paso=27&detalle=1`.

En T18 de Reloj, sigue en la lista cómo la manecilla pasa por los marcos con R = 1 hasta encontrar la víctima con R = 0.

![Decisión de Reloj en T18 con los marcos, la manecilla y la lista de microacciones](img/web_decision_reloj_t18.png)

## 10.5 Dos decisiones completas de WSClock

Usamos la cadena oficial, 3 marcos y **τ = 4**. La edad se calcula como **tiempo actual − TUU** cuando R = 0. Las listas `t27` y `t4` de [test_eventos.c](../src/test_eventos.c) comprueban los seis eventos de cada ejemplo, campo por campo.

### T27. Se pide leer la página 2 y se escribe la página 3

Al terminar T26, la manecilla apunta a M1. La página 2 está ausente y los tres marcos están ocupados. Es un **fallo**.

| Marco | Página | R | M | TUU |
|---|---|---|---|---|
| M1 | 3 | 0 | 1 | 22 |
| M2 | 0 | 0 | 1 | 25 |
| M3 | 4 | 1 | 0 | 26 |

| Orden | Evento | Recorrido de la manecilla |
|---|---|---|
| 1 | `ESCRITURA_PROGRAMADA` | M1 → M2. La página 3 tiene edad 27 − 22 = 5 > 4 y está sucia. Se guarda, M pasa de 1 a 0 y la página sigue en M1. |
| 2 | `EN_VENTANA` | M2 → M3. La página 0 tiene edad 27 − 25 = 2 ≤ 4. Sigue en memoria con M = 1. |
| 3 | `SEGUNDA_OPORTUNIDAD` | M3 → M1. En la página 4, R pasa de 1 a 0 y el TUU pasa de 26 a 27. |
| 4 | `VUELTA_SIN_VICTIMA` | La manecilla volvió a M1. Comienza el respaldo. |
| 5 | `VICTIMA` | En M1, la página 3 ya tiene R = 0 y M = 0. Sale por el motivo 16, con TUU = 22 y sin empate. |
| 6 | `CARGA` | M1 → M2. Entra la página 2 en M1 con R = 1, M = 0 y TUU = 27. |

**Al terminar T27** quedan páginas `[2,0,4]`, R = `[1,0,0]`, M = `[0,1,0]`, TUU = `[27,25,27]` y la manecilla en **M2**. El acumulado aumenta **una vez**. La escritura programada del primer evento dejó limpia a la víctima, de modo que se pasa directamente de la elección a la carga.

En el recorrido de la manecilla, fíjate en la primera fila, donde M1 pasa de M = 1 a M = 0, y en la fila de respaldo, donde el mismo marco resulta elegido.

![Decisión de WSClock en T27 con la escritura programada de M1 resaltada y el respaldo al final del recorrido](img/web_decision_wsclock_t27.png)

### T4. Las tres páginas reciben una segunda oportunidad

Se pide leer la página 2. Tras las tres primeras cargas, la manecilla apunta a M1. También es un **fallo**.

| Marco | Página | R | M | TUU |
|---|---|---|---|---|
| M1 | 7 | 1 | 0 | 1 |
| M2 | 0 | 1 | 1 | 2 |
| M3 | 1 | 1 | 0 | 3 |

| Orden | Evento | Recorrido de la manecilla |
|---|---|---|
| 1 | `SEGUNDA_OPORTUNIDAD` | M1 → M2. Página 7, R de 1 a 0 y TUU de 1 a 4. |
| 2 | `SEGUNDA_OPORTUNIDAD` | M2 → M3. Página 0, R de 1 a 0 y TUU de 2 a 4. Sigue sucia. |
| 3 | `SEGUNDA_OPORTUNIDAD` | M3 → M1. Página 1, R de 1 a 0 y TUU de 3 a 4. |
| 4 | `VUELTA_SIN_VICTIMA` | Termina la vuelta y empieza el respaldo desde M1. |
| 5 | `VICTIMA` | La página 7 de M1 cumple R = 0 y M = 0. Sale por el motivo 16, con TUU = 4 y sin empate. |
| 6 | `CARGA` | M1 → M2. Entra la página 2 en M1 con R = 1, M = 0 y TUU = 4. |

**Al terminar T4** quedan páginas `[2,0,1]`, R = `[1,0,0]`, M = `[0,1,0]`, TUU = `[4,4,4]` y la manecilla en **M2**. Hay **0 escrituras acumuladas**. La página 0, modificada en T2, continúa en M2.

## 10.6 Cómo compilar, ejecutar y validar

Desde la raíz del proyecto, con el entorno de [Emscripten del Paso 7](PASO_07_simulador_web.md) instalado, ejecuta lo siguiente.

```bash
cd src
make web           # recompila el motor de WebAssembly
make web-servir    # abre el servidor en http://localhost:8000
```

Abre [el simulador](http://localhost:8000/) en el navegador. En otra terminal, desde la raíz del proyecto, ejecuta las pruebas.

```bash
cd src
make test-eventos  # compila y ejecuta la prueba de eventos
make validar       # ejecuta los grupos V1 a V11
```

`make all` también compila `test_eventos`. Para la validación completa hacen falta Python 3, Node.js y el motor web compilado.

Para regenerar las capturas, deja abierto el servidor en el puerto 8000. En Windows, con Chrome o Edge instalado, ejecuta desde la raíz del proyecto el siguiente comando.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/capturas_web.ps1
```

## 10.7 Resultados de la validación

El grupo **V11** ejecuta los 12 algoritmos con 1 a 8 marcos sobre la cadena oficial, la de Belády y 300 cadenas pseudoaleatorias con patrón de escrituras. Son 302 × 8 × 12 = **28 992 simulaciones**.

La prueba parte de marcos vacíos y reproduce la secuencia. Antes de aplicar cada cambio verifica el valor anterior. Después compara los marcos, bits, tiempos, registros y puntero con el estado guardado. También comprueba que cada paso tenga un único acierto o carga, que la víctima coincida con la traza y que la suma de los eventos 7 y 13 coincida con las escrituras acumuladas y el total final.

| Comprobación | Resultado |
|---|---|
| Compilación con `-std=c11 -Wall -Wextra -pedantic -O2` | ✅ 0 advertencias |
| Consola y CSV con 1 a 8 marcos | ✅ 32 archivos idénticos byte a byte a los anteriores |
| Reproducción de eventos | ✅ 28 992 simulaciones y 945 504 pasos correctos, sin desbordes |
| WSClock con 3 marcos | ✅ Listas completas de T4 y T27 verificadas |
| `make validar` | ✅ **68/68 pruebas superadas** (V1 a V11) |

**Los resultados numéricos se conservaron.** La nueva traza permite explicar cómo se obtuvieron los mismos fallos, aciertos y escrituras en disco.
