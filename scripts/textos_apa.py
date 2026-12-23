"""Textos de la edición APA 7: fuente, motivo, explicación y lectura de cada algoritmo.

Marcadores que resuelve el generador: {cuadro}, {traza} y {figura} son los números
finales de la tabla horizontal, la traza detallada y la figura del algoritmo.
{umbral} es el número de la tabla de sensibilidad de WSClock.
"""

# (algoritmo, criterio, fuente original, explicación en libro, motivo)
TABLA_SELECCION = (
    ("FIFO", "Sale la que entró primero", "Belady (1966)", "Silberschatz et al. (2010)", "Punto de partida: solo usa el orden de llegada"),
    ("Óptimo", "Sale la que se usará más tarde", "Belady (1966)", "Silberschatz et al. (2010)", "Da el mínimo de fallos posible"),
    ("LRU", "Sale la que lleva más tiempo sin uso", "Mattson et al. (1970)", "Silberschatz et al. (2010)", "Aplica la recencia de forma exacta"),
    ("Reloj", "Segunda oportunidad con el bit R", "Corbató (1969)", "Tanenbaum y Bos (2023)", "Aproxima LRU con un bit por marco"),
    ("NRU", "Clase más baja según R y M", "—", "Tanenbaum y Bos (2023)", "Introduce el costo de guardar cambios"),
    ("LFU", "Sale la menos usada", "—", "Silberschatz et al. (2010)", "Usa la frecuencia en vez de la recencia"),
    ("MFU", "Sale la más usada", "—", "Silberschatz et al. (2010)", "Prueba el criterio opuesto a LFU"),
    ("Reloj mejorado", "Recorrido circular con R y M", "Corbató (1969)", "Silberschatz et al. (2010)", "Añade el bit M al recorrido de Reloj"),
    ("Aging", "Registro de ocho bits más bajo", "—", "Tanenbaum y Bos (2023)", "Aproxima LRU por software"),
    ("Working Set", "Fuera de la ventana de uso", "Denning (1968)", "Tanenbaum y Bos (2023)", "Decide por el conjunto de páginas en uso"),
    ("WSClock", "Ventana con recorrido circular", "Carr y Hennessy (1981)", "Tanenbaum y Bos (2023)", "Une Working Set, Reloj y el bit M"),
    ("Aleatorio", "Marco elegido al azar", "Belady (1966)", "Arpaci-Dusseau y Arpaci-Dusseau (2025)", "Sirve de control: no usa información"),
)
TITULO_SELECCION = "Criterio, fuente y motivo de elección de los doce algoritmos"
NOTA_SELECCION = ("*Nota.* R = bit de referencia; M = bit de modificación. La raya indica que la regla se tomó "
                  "del libro citado y que no se consultó un artículo de origen.")
TEXTO_SELECCION = (
    "Los doce algoritmos se eligieron para comparar cinco maneras de decidir: por orden de llegada, por recencia, "
    "por frecuencia, por ventana de uso y por el costo de guardar cambios. A ellas se suman dos referencias: "
    "Óptimo, que marca el mínimo de fallos, y Aleatorio, que decide sin información. La Tabla {seleccion} resume el "
    "criterio, la fuente y el motivo de cada elección.")

FICHAS = {
 "fifo": {
  "fuente": "Belady (1966) estudió FIFO entre las políticas que no consultan el uso de las páginas. La regla aplicada aquí es la de Silberschatz et al. (2010, sec. 9.4.2, p. 410). Se eligió como punto de partida porque es la más sencilla: basta conocer el orden de llegada. Además, permite observar la anomalía descrita por Belady et al. (1969), en la que añadir marcos aumenta los fallos.",
  "fundamento": "FIFO (*first in, first out*) trata la memoria como una cola. La página que entró primero ocupa la cabeza y es la primera en salir. Un acierto no cambia ese orden, así que una página muy usada puede salir solo por ser antigua.",
  "pasos": ("Buscar la página en los tres marcos. Si está, registrar el acierto y dejar la cola igual.",
            "Si falta y hay un marco libre, cargarla allí y ponerla al final de la cola.",
            "Si no hay marcos libres, retirar la página de la cabeza, cargar la nueva en ese marco y ponerla al final."),
  "lectura": "La Tabla {cuadro} muestra los marcos después de cada referencia y la Tabla {traza}, el orden de la cola. La Figura {figura} amplía T6. En T5 la página 0 tuvo un acierto, pero siguió en la cabeza. Por eso sale en T6 y vuelve a fallar en T7.",
  "resultado": "FIFO tuvo 25 fallos, 5 aciertos y 9 escrituras (83,33 % de fallos). En ocho reemplazos, la página retirada se pidió en el paso siguiente. Desde T18 hasta T30 todas las referencias fallan. Elegir la víctima cuesta O(1), porque basta leer el puntero.",
 },
 "optimo": {
  "fuente": "Belady (1966) presentó esta regla con el nombre MIN. La explicación y el ejemplo de comparación provienen de Silberschatz et al. (2010, sec. 9.4.3, p. 411). Se eligió porque da el menor número de fallos posible para una secuencia conocida. Con esa cota se puede medir cuánto se aleja cada una de las otras políticas.",
  "fundamento": "Óptimo retira la página cuyo próximo uso está más lejos. Si una página no vuelve a pedirse, es la mejor candidata. La regla necesita conocer las referencias futuras. Un sistema operativo no dispone de ellas; el simulador sí, porque recibe la secuencia completa.",
  "pasos": ("Buscar la página en los tres marcos. Si está, registrar el acierto.",
            "Si falta y hay un marco libre, cargarla en el de menor índice.",
            "Si no hay marcos libres, localizar el próximo uso de cada página residente y retirar la más lejana. Si varias no vuelven a usarse, elegir el marco de menor índice."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el paso en que se usará de nuevo cada página. En un reemplazo, esos valores corresponden a las candidatas antes del cambio. La Figura {figura} amplía T18: la página 0 se usará en T19, la 1 en T20 y la 2 en T23. Sale la 2.",
  "resultado": "Óptimo tuvo 15 fallos, 15 aciertos y 6 escrituras (50,00 % de fallos). Ninguna página retirada se pidió en el paso siguiente. Con m marcos y n referencias pendientes, la búsqueda puede costar O(mn) por reemplazo.",
 },
 "lru": {
  "fuente": "Mattson et al. (1970) analizaron LRU dentro de los algoritmos de pila, que no sufren la anomalía de Belády. La regla aplicada es la de Silberschatz et al. (2010, sec. 9.4.4, p. 412) y Tanenbaum y Bos (2023, sec. 3.4.6). Se eligió porque aplica la recencia de forma exacta. Sirve para juzgar las versiones aproximadas, como Reloj y Aging.",
  "fundamento": "LRU (*least recently used*) supone que una página usada hace poco volverá a usarse pronto. Mira al pasado para estimar el futuro: retira la página que lleva más tiempo sin uso. A diferencia de FIFO, cada acierto renueva la posición de la página.",
  "pasos": ("Buscar la página en los tres marcos. Si está, anotar el paso actual como su último uso.",
            "Si falta y hay un marco libre, cargarla y anotar el paso actual.",
            "Si no hay marcos libres, retirar la página con la marca de último uso más baja."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el paso del último uso de cada página. La Figura {figura} amplía T6: la página 1 se usó en T3, la 2 en T4 y la 0 en T5. Sale la 1. FIFO, en ese mismo paso, retira la 0.",
  "resultado": "LRU tuvo 22 fallos, 8 aciertos y 8 escrituras (73,33 % de fallos). Las últimas diez referencias fallan porque, entre dos usos de una misma página, se piden al menos otras tres distintas. La selección recorre m marcas y cuesta O(m).",
 },
 "reloj": {
  "fuente": "Corbató (1969) describió para Multics un algoritmo con un puntero circular y bits de uso, y lo presentó como una aproximación a LRU con la sencillez de FIFO. La regla aplicada es la de Tanenbaum y Bos (2023, sec. 3.4.5, pp. 211–212) y Silberschatz et al. (2010, sec. 9.4.5.2). Se eligió porque muestra cómo aproximar la recencia con un solo bit por marco.",
  "fundamento": "Los marcos se ordenan en círculo y una manecilla señala el próximo por revisar. El bit R indica si la página se usó desde la última revisión. Si R vale 1, la página recibe una segunda oportunidad: R pasa a 0 y la manecilla avanza. Si R vale 0, la página sale.",
  "pasos": ("Buscar la página en los tres marcos. Si está, poner su bit R en 1. La manecilla no se mueve.",
            "Si falta y hay un marco libre, cargarla en el de menor índice con R = 1.",
            "Si no hay marcos libres, revisar el marco señalado. Mientras R valga 1, ponerlo en 0 y avanzar.",
            "Reemplazar la primera página con R = 0, poner R en 1 y dejar la manecilla en el marco siguiente."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el bit R de cada uno, la posición de la manecilla y las segundas oportunidades concedidas. La Figura {figura} amplía T4. Las tres páginas se cargaron con R = 1, así que la manecilla limpia los tres bits, regresa a M1 y retira la página 7.",
  "resultado": "Reloj tuvo 24 fallos, 6 aciertos y 9 escrituras (80,00 % de fallos). Se acerca a FIFO porque, cuando todas las páginas tienen R = 1, la vuelta completa termina en el marco donde empezó. La búsqueda revisa como máximo una vuelta más un marco, O(m).",
 },
 "nru": {
  "fuente": "La regla se tomó de Tanenbaum y Bos (2023, sec. 3.4.2, pp. 209–210). Se eligió porque es la primera de la lista que atiende el costo de guardar cambios: usa el bit R para el uso reciente y el bit M para las modificaciones pendientes.",
  "fundamento": "NRU (*not recently used*) clasifica cada página con el par (R, M). La clase 0 no tiene uso reciente ni cambios; la 1 tiene cambios; la 2 tiene uso reciente; y la 3, ambas condiciones. Sale una página de la clase ocupada más baja. El uso reciente pesa más que los cambios pendientes.",
  "pasos": ("Al iniciar T6, T11, T16, T21 y T26, poner en 0 todos los bits R.",
            "Buscar la página. Si está, poner R en 1. Si la operación es escritura, poner también M en 1.",
            "Si falta y hay un marco libre, cargarla con R = 1 y con M según la operación.",
            "Si no hay marcos libres, retirar una página de la clase más baja. En caso de empate, sale la que llegó primero."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, los bits R y M, la clase de la víctima y los pasos en que se limpia R. La Figura {figura} amplía T21. Al limpiar R, las páginas 1 y 7 quedan en la clase 0 y la 0, en la clase 1. Sale la 1 porque llegó antes que la 7.",
  "resultado": "NRU tuvo 21 fallos, 9 aciertos y 7 escrituras (70,00 % de fallos). El intervalo de limpieza influye en el resultado: tras limpiar R, una página usada poco antes puede quedar en una clase baja. La búsqueda recorre los m marcos, O(m).",
 },
 "lfu": {
  "fuente": "La regla se tomó de Silberschatz et al. (2010, sec. 9.4.6, pp. 416–417). Se eligió para contrastar la recencia con la frecuencia: ya no importa cuándo se usó una página, sino cuántas veces.",
  "fundamento": "LFU (*least frequently used*) lleva un contador de accesos por página. Supone que una página con muchos accesos seguirá siendo necesaria, por lo que retira la de menor cuenta. Su debilidad es que una página muy usada al inicio puede permanecer aunque deje de necesitarse.",
  "pasos": ("Buscar la página en los tres marcos. Si está, sumar 1 a su contador.",
            "Si falta y hay un marco libre, cargarla con el contador en 1.",
            "Si no hay marcos libres, retirar la página con el contador más bajo. En caso de empate, sale la que llegó primero. Su cuenta se pierde al salir."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el contador de cada página. La Figura {figura} amplía T6. La página 0 tiene dos accesos; la 1 y la 2, uno. En el empate sale la 1, que llegó en T3, antes que la 2.",
  "resultado": "LFU tuvo 19 fallos, 11 aciertos y 4 escrituras (63,33 % de fallos). La página 0 permanece desde T2 y la 3, desde T10, porque sus contadores son los más altos. A partir de T11, todos los reemplazos ocurren en M3. Buscar el contador mínimo cuesta O(m).",
 },
 "mfu": {
  "fuente": "La regla se tomó de Silberschatz et al. (2010, sec. 9.4.6, pp. 416–417). Se eligió como contraste directo de LFU: usa el mismo contador y decide al revés. Así se ve cuánto depende el resultado de interpretar la frecuencia.",
  "fundamento": "MFU (*most frequently used*) retira la página con más accesos. Parte de la idea de que una página con pocos accesos acaba de llegar y todavía se necesitará. Cuando el programa vuelve una y otra vez a las mismas páginas, el criterio expulsa justo las que hacen falta.",
  "pasos": ("Buscar la página en los tres marcos. Si está, sumar 1 a su contador.",
            "Si falta y hay un marco libre, cargarla con el contador en 1.",
            "Si no hay marcos libres, retirar la página con el contador más alto. En caso de empate, sale la que llegó primero."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el contador de cada página. La Figura {figura} amplía T6. La página 0 tiene dos accesos y sale por ser la más usada. En T7 se pide de nuevo y produce otro fallo.",
  "resultado": "MFU tuvo 25 fallos, 5 aciertos y 9 escrituras (83,33 % de fallos). En esta secuencia, sus marcos y sus víctimas coinciden con los de FIFO en los 30 pasos. La coincidencia pertenece a este ensayo y no hace equivalentes a las dos reglas. Buscar el contador máximo cuesta O(m).",
 },
 "reloj_mejorado": {
  "fuente": "Considerar las páginas modificadas dentro del recorrido circular también se atribuye a Corbató (1969), según Arpaci-Dusseau y Arpaci-Dusseau (2025, sec. 22.9, p. 13). La regla aplicada es la de Silberschatz et al. (2010, sec. 9.4.5.3, p. 416). Se eligió para comprobar qué cambia en Reloj al añadir el bit M.",
  "fundamento": "La manecilla busca primero una página sin uso reciente y sin cambios, es decir, (R, M) = (0, 0). Esa página puede salir sin escribirse en disco. Si no la encuentra, acepta una página sin uso reciente aunque tenga cambios, (0, 1). Durante esa segunda búsqueda limpia los bits R que deja atrás.",
  "pasos": ("Buscar la página. Si está, poner R en 1. Si la operación es escritura, poner también M en 1.",
            "Si falta y hay un marco libre, cargarla con R = 1 y con M según la operación.",
            "Si no hay marcos libres, dar una primera pasada en busca de (0, 0), sin cambiar bits.",
            "Si no aparece, dar una segunda pasada en busca de (0, 1) y poner R en 0 en los marcos que se dejan atrás.",
            "Repetir ambas pasadas si hace falta. Al reemplazar, la manecilla queda en el marco siguiente."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, los bits R y M, la manecilla y la pasada en que se halló la víctima. La Figura {figura} amplía T18. Los tres marcos tienen R = 1. La segunda pasada limpia esos bits y la tercera encuentra la página 1, que no tiene cambios.",
  "resultado": "Reloj mejorado tuvo 21 fallos, 9 aciertos y 6 escrituras (70,00 % de fallos). Frente a Reloj, reduce tres fallos y tres escrituras en esta secuencia. A cambio, revisa más marcos por decisión. El número de pasadas está acotado, por lo que la búsqueda cuesta O(m).",
 },
 "aging": {
  "fuente": "La regla se tomó de Tanenbaum y Bos (2023, sec. 3.4.7, fig. 3-17, pp. 213–214); Silberschatz et al. (2010, sec. 9.4.5.1) describen el mismo registro de bits de referencia. Se eligió porque aproxima LRU por software, sin anotar el momento de cada acceso.",
  "fundamento": "Cada marco tiene un registro de ocho bits que resume su historia. En cada tic, el registro se desplaza a la derecha y el bit R entra por la izquierda. Así, un uso reciente pesa más que uno antiguo. La página con el registro más bajo es la que lleva más tiempo sin uso.",
  "pasos": ("Buscar la página. Si está, poner R en 1.",
            "Si falta y hay un marco libre, cargarla con R = 1.",
            "Si no hay marcos libres, retirar la página con el registro más bajo. En caso de empate, elegir el marco de menor índice.",
            "Al cerrar cada referencia, desplazar los registros, introducir R por la izquierda y poner R en 0."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, los registros después del tic. La Figura {figura} amplía T8. Los registros previos valen 16 para la página 2, 164 para la 0 y 64 para la 3. Sale la 2, que tiene el valor más bajo.",
  "resultado": "Aging tuvo 22 fallos, 8 aciertos y 8 escrituras (73,33 % de fallos). Sus marcos y sus víctimas coinciden con los de LRU en los 30 pasos. En este ensayo hay un tic por referencia, de modo que dos usos nunca caen en el mismo intervalo. Actualizar los m registros cuesta O(m).",
 },
 "working_set": {
  "fuente": "Denning (1968) propuso el modelo del conjunto de trabajo. La versión aplicada es la de Tanenbaum y Bos (2023, sec. 3.4.8, fig. 3-19, pp. 214–218). Se eligió porque cambia la pregunta: en lugar de ordenar las páginas, decide cuáles pertenecen al grupo que el proceso está usando.",
  "fundamento": "El conjunto de trabajo reúne las páginas usadas dentro de una ventana reciente, τ. Si una página queda fuera de esa ventana, el proceso ya no parece necesitarla. El simulador guarda para cada marco el bit R y el tiempo del último uso conocido (TUU). La edad es el paso actual menos el TUU.",
  "pasos": ("Al iniciar T6, T11, T16, T21 y T26, poner en 0 todos los bits R.",
            "Buscar la página. Si está, poner R en 1. El TUU no cambia hasta el siguiente barrido.",
            "Si falta y hay un marco libre, cargarla con R = 1 y TUU igual al paso actual.",
            "Si no hay marcos libres, recorrer los marcos. Si R vale 1, actualizar el TUU al paso actual.",
            "Retirar la primera página con R = 0 y edad mayor que τ = 4.",
            "Si ninguna cumple, retirar la de mayor edad con R = 0. Si todas tienen R = 1, elegir M1."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, los valores de R y TUU y la regla que eligió a la víctima. La Figura {figura} amplía T23. La página 7 tiene R = 0 y TUU = 18. Su edad es 23 − 18 = 5, mayor que 4. Está fuera de la ventana y sale.",
  "resultado": "Working Set tuvo 20 fallos, 10 aciertos y 7 escrituras (66,67 % de fallos). La ventana decide una sola víctima, la página 7 en T23; en los demás reemplazos actúan las reglas de respaldo. Solo en un reemplazo se pidió de nuevo la página retirada en el paso siguiente. El barrido cuesta O(m).",
 },
 "wsclock": {
  "fuente": "Carr y Hennessy (1981) propusieron WSClock. La regla se contrastó con Tanenbaum y Bos (2023, sec. 3.4.9, fig. 3-20, pp. 218–220). Se eligió porque reúne en una política tres ideas ya estudiadas por separado: la ventana de Working Set, la manecilla de Reloj y el bit M.",
  "fundamento": "La manecilla recorre los marcos en círculo. Una página con R = 1 está en uso y se conserva. Con R = 0 se calcula su edad: si no supera τ, sigue en el conjunto de trabajo. Si la supera y no tiene cambios, sale. Si tiene cambios, se programa su escritura y la manecilla continúa, para no detener el reemplazo.",
  "pasos": ("Buscar la página. Si está, poner R en 1 y actualizar su TUU al paso actual.",
            "Si falta y hay un marco libre, cargarla con R = 1 y TUU igual al paso actual.",
            "Si no hay marcos libres, revisar el marco señalado. Si R vale 1, ponerlo en 0, actualizar el TUU y avanzar.",
            "Si R vale 0 y la edad no supera τ = 4, conservar la página y avanzar.",
            "Si la edad supera τ, retirar la página cuando M = 0. Cuando M = 1, programar su escritura, poner M en 0 y avanzar.",
            "Tras una vuelta sin víctima, elegir el primer marco con R = 0 y M = 0. Si no existe, elegir el marco señalado."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, los valores de R, M y TUU, la manecilla y las escrituras programadas. La Figura {figura} amplía T27. En M1, la página 3 tiene edad 5 y cambios pendientes: se programa su escritura. En M2, la página 0 tiene edad 2 y se conserva. En M3, la página 4 tiene R = 1 y se limpia. La vuelta termina sin víctima y el respaldo elige M1, que ya quedó con R = 0 y M = 0.",
  "resultado": "WSClock tuvo 19 fallos, 11 aciertos y 4 escrituras (63,33 % de fallos). Los 16 reemplazos se resuelven con la regla de respaldo: en ninguna vuelta aparece una página con R = 0, edad mayor que 4 y M = 0. El resultado depende de τ, como muestra la Tabla {umbral}. Cada barrido cuesta O(m).",
 },
 "aleatorio": {
  "fuente": "Belady (1966) incluyó la elección al azar en su comparación de políticas. La regla aplicada es la de Arpaci-Dusseau y Arpaci-Dusseau (2025, sec. 22.4, fig. 22.3, p. 6). Se eligió como control: si una política no mejora al azar, la información que guarda no le ayudó en esa secuencia.",
  "fundamento": "Aleatorio elige cualquier marco sin mirar el orden de llegada, el uso ni los cambios. Un número obtenido con un generador decide la víctima. Para repetir el ensayo, el simulador usa un generador congruencial con semilla fija, 42.",
  "pasos": ("Buscar la página en los tres marcos. Si está, registrar el acierto.",
            "Si falta y hay un marco libre, cargarla en el de menor índice.",
            "Si no hay marcos libres, generar un número x y calcular el resto de x entre 3. El resto 0 corresponde a M1; el 1, a M2; y el 2, a M3."),
  "lectura": "La Tabla {cuadro} muestra los marcos y la Tabla {traza}, el número generado, el resto y el marco elegido. El número solo cambia cuando hay un reemplazo. La Figura {figura} amplía T4: el resto es 0 y sale la página 7, que ocupa M1.",
  "resultado": "Aleatorio tuvo 20 fallos, 10 aciertos y 8 escrituras (66,67 % de fallos) con la semilla 42. Con las semillas 1 a 10 000, el promedio fue de 21,4 fallos, con un mínimo de 15 y un máximo de 29. Por eso, el valor de una semilla no representa por sí solo a la política. Elegir el marco cuesta O(1).",
 },
}

# Traza detallada: grupos de columnas propias de cada algoritmo (encabezado, subcolumnas).
MARCOS = ("M1", "M2", "M3")
COLUMNAS = {
    "fifo": (("Cola, de la más antigua a la más reciente", ()),),
    "optimo": (("Próximo uso (paso)", MARCOS),),
    "lru": (("Último uso (paso)", MARCOS),),
    "reloj": (("Bit R", MARCOS), ("Manecilla", ()), ("Segundas oportunidades", ())),
    "nru": (("Bit R", MARCOS), ("Bit M", MARCOS), ("Clase", ()), ("Limpieza de R", ())),
    "lfu": (("Accesos", MARCOS),),
    "mfu": (("Accesos", MARCOS),),
    "reloj_mejorado": (("Bit R", MARCOS), ("Bit M", MARCOS), ("Manecilla", ()), ("Pasada", ())),
    "aging": (("Registro de ocho bits", MARCOS),),
    "working_set": (("Bit R", MARCOS), ("TUU", MARCOS), ("Limpieza de R", ()), ("Regla aplicada", ())),
    "wsclock": (("Bit R", MARCOS), ("Bit M", MARCOS), ("TUU", MARCOS), ("Manecilla", ()), ("Escrituras programadas", ())),
    "aleatorio": (("Número x", ()), ("Resto de x entre 3", ()), ("Marco elegido", ())),
}
REGLAS_WS = {"fuera del WS": "Fuera de la ventana", "todas en WS: la mas vieja": "Mayor edad", "todas R=1: M1": "Todas con R = 1"}
NOTA_TRAZA = {
    "fifo": "La cola se lee de izquierda a derecha.",
    "optimo": "N = no vuelve a usarse. En un reemplazo, los valores son los de las candidatas antes del cambio.",
    "lru": "", "reloj": "La manecilla es la posición al terminar el paso.",
    "nru": "Clase = clase de la víctima.", "lfu": "", "mfu": "",
    "reloj_mejorado": "La manecilla es la posición al terminar el paso.",
    "aging": "Los registros se muestran después del tic.",
    "working_set": "TUU = tiempo del último uso conocido.",
    "wsclock": "TUU = tiempo del último uso. La manecilla es la posición al terminar el paso.",
    "aleatorio": "",
}
