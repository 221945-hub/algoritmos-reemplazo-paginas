"""Lectura del informe vigente y correcciones de la edición en Word."""
from dataclasses import dataclass
from pathlib import Path
import re

TEXTO_BASE = Path(__file__).resolve().parents[1] / "informe" / "texto_base_v2.txt"
ALGORITMOS = (
    "fifo", "optimo", "lru", "reloj", "nru", "lfu", "mfu",
    "reloj_mejorado", "aging", "working_set", "wsclock", "aleatorio",
)
NOMBRES = (
    "FIFO", "Óptimo", "LRU", "Reloj", "NRU", "LFU", "MFU",
    "Reloj mejorado", "Aging", "Working Set", "WSClock", "Aleatorio",
)
COMANDOS = """cd src
make
../build/simulador -a 4
../build/simulador -a 11
../build/simulador -r -o ../build/resumen.csv -t ../build/trazas.csv
make validar
make web-servir"""
UMBRAL = (
    ("τ", "Fallos", "Aciertos", "Escrituras"),
    ("1", "22", "8", "7"), ("2", "20", "10", "6"), ("3", "18", "12", "4"),
    ("4 (ensayo principal)", "19", "11", "4"), ("5 a 10", "18", "12", "3"),
)
CAPTURAS = {
    18: "Vista paso a paso de Reloj en T18. La página 7 sustituye a la página 1.",
    19: "Decisión de Reloj en T18. La manecilla limpia R en los tres marcos y regresa a M2.",
    20: "Decisión de WSClock en T27. Se programa la escritura de la página 3 y el respaldo la elige.",
    21: "Vista comparativa del simulador web con la cadena principal.",
}
INTRO_CODIGO = (
    "Los listados siguientes son los módulos en C que produjeron las trazas. "
    "Los comentarios identifican qué estado se actualiza y cuándo se decide la víctima. "
    "Las llamadas que registran eventos alimentan la vista paso a paso y no cambian la elección. "
    "Los archivos comunes de configuración, registro y ejecución se incluyen en la carpeta src del proyecto."
)


@dataclass
class Linea:
    pagina: int
    tam: float
    x: float
    texto: str


@dataclass
class Bloque:
    tipo: str
    texto: str
    numero: int = 0
    cuerpo: tuple[str, ...] = ()
    nota: str = ""


def plano(texto):
    return re.sub(r"\*\*([^*]+)\*\*|\*([^*]+)\*|`([^`]+)`",
                  lambda m: next(g for g in m.groups() if g is not None), texto)


def unir(lineas):
    """La extracción presenta cortes físicos y guiones tipográficos de fin de línea."""
    acumulado = ""
    for linea in lineas:
        linea = re.sub(r" {2,}", " ", linea.strip())
        if not acumulado:
            acumulado = linea
        elif acumulado.endswith("Arpaci-") and linea.startswith("Dusseau"):
            acumulado += linea
        elif re.search(r"[^\W\d_]-$", acumulado) and re.match(r"[^\W\d_]", linea):
            acumulado = acumulado[:-1] + linea
        else:
            acumulado += " " + linea
    return acumulado


EPIGRAFE = re.compile(r"\*\*(Tabla|Figura) (\d+)\*\*")
LISTA = re.compile(r"(?:\d+\. |• )")
# Principios de párrafo que comparten coordenada y tamaño con la línea anterior.
INICIOS = (
    "Los fallos repetidos pueden prolongar", "Este proyecto implementa",
    "Ante la misma carga", "En el ensayo del proyecto, FIFO retira",
    "La columna *Recursos*", "El archivo `Cronograma.xml`",
    "La entrada `src/main.c`",
)


def leer(ruta):
    lineas = []
    pagina = 0
    for numero, cruda in enumerate(ruta.read_text(encoding="utf-8-sig").splitlines(), 1):
        marca = re.fullmatch(r"\s*<!-- pagina (\d+) -->\s*", cruda)
        if marca:
            pagina = int(marca[1])
        elif cruda.strip():
            try:
                tam, x, texto = cruda.split("|", 2)
                if not (re.fullmatch(r"\d+", texto.strip()) and float(x) >= 295
                        and int(texto.strip()) == pagina):
                    lineas.append(Linea(pagina, float(tam), float(x), texto.strip()))
            except ValueError as error:
                raise ValueError(f"{ruta}:{numero}: se esperaba tamaño|x|texto") from error
    cubierta = [l.texto for l in lineas if l.pagina == 1]
    lineas = [l for l in lineas if l.pagina != 1]
    if len(cubierta) != 18:
        raise ValueError(f"Portada inesperada en {ruta} ({len(cubierta)} líneas)")
    bloques = []
    i = 0
    referencias = False
    while i < len(lineas):
        l = lineas[i]
        match = EPIGRAFE.fullmatch(l.texto)
        if match:
            clase, numero = match[1].lower(), int(match[2])
            titulo = plano(lineas[i + 1].texto)
            i += 2
            datos = []
            while i < len(lineas) and not lineas[i].texto.startswith("*Nota.*"):
                if EPIGRAFE.fullmatch(lineas[i].texto):
                    raise ValueError(f"Falta la nota de {clase} {numero}")
                if clase == "tabla":
                    datos.append(lineas[i].texto)
                i += 1
            if i == len(lineas):
                raise ValueError(f"Falta la nota de {clase} {numero}")
            nota = [lineas[i].texto]
            i += 1
            while i < len(lineas) and lineas[i].tam == 10 and lineas[i].x == 69:
                nota.append(lineas[i].texto)
                i += 1
            bloques.append(Bloque(clase, titulo, numero, tuple(datos), unir(nota)))
            continue
        if l.tam == 7 and l.pagina == 38:
            while i < len(lineas) and lineas[i].tam == 7:
                i += 1
            bloques.append(Bloque("codigo", COMANDOS))
            bloques.append(Bloque("texto", "La última orden abre el simulador web en http://localhost:8000."))
            continue
        if l.tam >= 14 and l.texto.startswith("**"):
            referencias = plano(l.texto) == "Referencias bibliográficas"
            bloques.append(Bloque("titulo", plano(l.texto), int(l.tam)))
            i += 1
            continue
        if re.fullmatch(r"\*\*[^*]+\*\*", l.texto):
            bloques.append(Bloque("rotulo", l.texto))
            i += 1
            continue
        if l.pagina == 8 and l.tam == 11 and re.match(r"I[1-5] · ", l.texto):
            for estudiante in re.split(r"\s+(?=I[1-5] · )", l.texto):
                bloques.append(Bloque("texto", estudiante))
            i += 1
            continue
        tipo = "lista" if LISTA.match(l.texto) else ("referencia" if referencias else "texto")
        partes = [l.texto]
        i += 1
        while i < len(lineas):
            sig = lineas[i]
            if (sig.pagina != l.pagina or sig.tam >= 14 or sig.tam in (7, 11)
                    or sig.texto.startswith("**") or LISTA.match(sig.texto)
                    or sig.texto.startswith(INICIOS)
                    or (referencias and sig.x == 69)
                    or (tipo == "lista" and sig.x == 69)):
                break
            partes.append(sig.texto)
            i += 1
        bloques.append(Bloque(tipo, unir(partes)))
    return cubierta, corregir(bloques)


def reemplazar(texto, anterior, nuevo):
    if anterior not in texto:
        raise ValueError(f"No se encontró el pasaje para corregir: {anterior}")
    return texto.replace(anterior, nuevo, 1)


def corregir(bloques):
    intro = next(i for i, b in enumerate(bloques)
                 if b.texto.startswith("Los fallos repetidos pueden prolongar la ejecución de un proceso."))
    bloques.insert(intro - 1, bloques.pop(intro))
    salida = []
    seccion = ""
    for b in bloques:
        t = b.texto
        if b.tipo == "titulo":
            seccion = t
        if b.tipo == "tabla" and b.numero == 3:
            b.nota = reemplazar(b.nota, "operaciones R y W", "operaciones L y E")
        if t == "El recorrido del paso T27 se muestra debajo de la traza detallada.":
            continue
        if t.startswith("En el ensayo del proyecto, FIFO retira"):
            t = reemplazar(t, "En el ensayo del proyecto, FIFO retira la página 0 en T6.",
                           "En el ensayo del proyecto, FIFO, que retira la página que lleva más tiempo en memoria, saca la página 0 en T6.")
        elif t.startswith("**Identificadores.**"):
            t = reemplazar(t, "En los CSV, el acierto se codifica H (*hit*).",
                           "Los CSV conservan los códigos del programa: H (*hit*) para el acierto, R para lectura y W para escritura.")
        elif t.startswith("**Lectura, escritura y bits.**"):
            t = reemplazar(t, "En la columna *Op.*, el código `R` significa lectura y el código `W`, escritura.",
                           "En la columna Op., el código L significa lectura y el código E, escritura. Se usan estas letras para que la operación no se confunda con el bit R.")
        elif seccion.startswith("2.3.11 ") and t.startswith("3. "):
            t += " Un acierto pone R en 1, pero no actualiza el TUU: eso ocurre en el siguiente barrido."
        elif seccion.startswith("2.3.11 ") and t.startswith("**Alcance del criterio.**"):
            t += " En este ensayo, la ventana decide una sola víctima, la página 7 en T23. En los demás reemplazos actúa la regla de respaldo."
        elif seccion.startswith("2.3.12 ") and t.startswith("3. "):
            t = "3. Un acierto pone R en 1 y actualiza el TUU al paso actual. " + t[3:]
        elif seccion.startswith("2.3.12 ") and t.startswith("19 fallos,"):
            salida.append(b)
            salida.append(Bloque("texto", "Con esta secuencia, los 16 reemplazos se resuelven con la regla de respaldo: en ninguna vuelta aparece una página con R en 0, edad mayor que cuatro y M en 0. En T27, la página 3 cumple la edad, pero está modificada. Su escritura se programa en ese mismo paso y el respaldo la encuentra ya limpia."))
            continue
        elif seccion.startswith("2.3.13 ") and t.startswith("**Alcance del criterio.**"):
            t = reemplazar(t, "Para caracterizar la variabilidad sería necesario ensayar varias semillas.",
                           "Con las semillas 1 a 10 000 y la misma secuencia, el promedio fue de 21,4 fallos, con un mínimo de 15 y un máximo de 29. El resultado de 20 fallos corresponde a la semilla 42 y no representa por sí solo a la política.")
        elif seccion.startswith("A.1 ") and t.startswith("La configuración"):
            t += " También guarda cada acción de la decisión, como la revisión de un marco o el cambio de un bit. La vista web lee ese registro para explicar por qué sale cada página."
        elif t.startswith("**Comparación con los antecedentes.**"):
            salida.append(Bloque("texto", "**Efecto de los parámetros.** El resultado de WSClock depende del umbral τ. La Tabla 29 repite el ensayo principal con valores de 1 a 10. Con τ = 4 se obtienen 19 fallos; con τ = 3 y desde τ = 5 hasta 10, 18. Con τ = 1, la política llega a 22, igual que LRU. En Working Set, los mismos cambios de ventana dejan 20 fallos y siete escrituras. Por eso, el segundo lugar de WSClock vale para τ = 4 y para esta secuencia."))
            salida.append(Bloque("tabla", "Fallos y escrituras de WSClock según el umbral τ", 29,
                                nota="*Nota.* Elaboración propia. Tres marcos y la secuencia común de treinta referencias. Solo cambia τ."))
        elif seccion.startswith("A.4 ") and t.startswith("2. "):
            t = "2. **Contraste con las tablas del informe.** Se compilaron los doce módulos con GCC, C11 y advertencias activadas. Se compararon los 360 pasos de las tablas de este informe con la salida del simulador, verificando el ID de paso, página, operación, contenido de los tres marcos, acierto o fallo y víctima. Los campos coincidieron en los 360 casos."
        elif seccion.startswith("A.4 ") and t.startswith("El proyecto de origen"):
            t = "La batería automática del proyecto reúne 68 comprobaciones, todas superadas. Incluye la comparación con una implementación de referencia independiente sobre 400 cadenas aleatorias. También reproduce, acción por acción, las decisiones de 28 992 simulaciones con uno a ocho marcos y comprueba que cada una conduzca al estado y a la víctima registrados."
        elif t.startswith("Las capturas originales"):
            t = "El simulador web ejecuta el mismo motor en C, compilado a WebAssembly, y ofrece dos vistas. La vista paso a paso avanza por referencia y muestra, para cada marco, la página, los bits R y M y los contadores. También permite recorrer cada acción de una decisión y explica por qué sale la página elegida. La vista comparativa ordena las políticas para la misma carga. El archivo src/web/api_web.c expone el estado del motor para la interfaz."
        elif b.tipo == "figura" and b.numero == 18:
            salida.append(Bloque("figura", CAPTURAS[18], 18, nota=b.nota))
            salida.append(Bloque("texto", "Las Figuras 19 y 20 amplían dos decisiones. En la segunda, la tabla muestra las condiciones que se evalúan en cada marco."))
            for numero in (19, 20):
                salida.append(Bloque("figura", CAPTURAS[numero], numero, nota=b.nota))
            continue
        elif b.tipo == "figura" and b.numero == 19:
            b.numero, t = 21, CAPTURAS[21]
        elif t == "A.7 Conclusiones":
            t = "A.6 Conclusiones"
        elif seccion == "A.7 Conclusiones" and t.startswith("3. "):
            t = reemplazar(t, "El orden depende de la carga y de los marcos.",
                           "El orden depende de la carga, de los marcos y de los parámetros.")
            t += " Con WSClock, cambiar τ de cuatro a cinco baja los fallos de 19 a 18."
        b.texto = t
        salida.append(b)
    figura_wsclock = next(i for i, b in enumerate(salida)
                          if b.tipo == "figura" and b.numero == 12)
    figura = salida.pop(figura_wsclock)
    cuadro_wsclock = next(i for i, b in enumerate(salida)
                          if b.tipo == "tabla" and b.numero == 24)
    salida.insert(cuadro_wsclock + 1, figura)
    salida.extend((Bloque("titulo", "A.7 Código fuente", 14), Bloque("texto", INTRO_CODIGO)))
    for i, modulo in enumerate(ALGORITMOS, 1):
        salida.extend((Bloque("titulo", f"A.7.{i} {modulo}.c", 14), Bloque("modulo", modulo)))
    return salida
