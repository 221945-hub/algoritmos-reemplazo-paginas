#!/usr/bin/env python3
"""Reconstruye el informe en Word. Requiere python-docx 1.x y matplotlib."""
import argparse
import csv
from pathlib import Path
import re
import sys

import contenido_informe_4 as contenido
import textos_apa as apa

RAIZ = Path(__file__).resolve().parents[1]
FIGURAS = RAIZ / "informe" / "figuras"
SALIDA = RAIZ / "Informe_UNSAAC_Reemplazo_de_Paginas_APA7.docx"
TRAZAS = RAIZ / "resultados" / "trazas_3marcos.csv"
RESUMEN = RAIZ / "resultados" / "resumen_3marcos.csv"
CAPTURAS = ("web_paso_a_paso", "web_decision_reloj_t18",
            "web_decision_wsclock_t27", "web_comparar")
IMAGENES = {n: FIGURAS / f"fig{n:02}.png" for n in range(1, 18)}
IMAGENES[14] = FIGURAS / "figA1.png"
IMAGENES.update({n: RAIZ / "docs" / "img" / f"{nombre}.png"
                 for n, nombre in enumerate(CAPTURAS, 18)})
ESCUDO = FIGURAS / "escudo.png"
MODULOS = {m: RAIZ / "src" / "algoritmos" / f"{m}.c" for m in contenido.ALGORITMOS}
OP = {"R": "L", "W": "E"}
AF = {"H": "A", "F": "F"}
GUION = "—"
CAB_TRAZA = (("Paso", ()), ("Página", ()), ("Op.", ()), ("Marcos", apa.MARCOS),
            ("A/F", ()), ("Sale", ()))


def verificar_archivos(texto):
    entradas = [texto, TRAZAS, RESUMEN, ESCUDO, *MODULOS.values()]
    entradas.extend(ruta for n, ruta in IMAGENES.items() if n not in (14, 15))
    faltan = [str(ruta) for ruta in entradas if not ruta.is_file()]
    if not FIGURAS.is_dir():
        faltan.append(str(FIGURAS))
    if faltan:
        raise FileNotFoundError("Faltan archivos de entrada:\n  " + "\n  ".join(faltan))


def leer_csv(ruta, columnas):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if not set(columnas).issubset(lector.fieldnames or ()):
            raise ValueError(f"Columnas inesperadas en {ruta}")
        return list(lector)


def cargar_datos():
    traza = leer_csv(TRAZAS, ("ID", "Paso", "Pagina", "Operacion", "M1", "M2", "M3",
                             "Resultado", "Victima", "Auxiliar"))
    por_id = {i: [] for i in range(1, 13)}
    for fila in traza:
        por_id[int(fila["ID"])].append(fila)
    for i, filas in por_id.items():
        filas.sort(key=lambda f: int(f["Paso"]))
        if [int(f["Paso"]) for f in filas] != list(range(1, 31)):
            raise ValueError(f"{TRAZAS}: el algoritmo {i} debe tener los pasos 1 a 30")
    resumen = leer_csv(RESUMEN, ("ID", "Algoritmo", "Fallos", "Aciertos", "Escrituras_Disco",
                                "Tasa_Fallos_Pct"))
    if sorted(int(r["ID"]) for r in resumen) != list(range(1, 13)):
        raise ValueError(f"{RESUMEN}: se esperaba un resultado por cada algoritmo")
    return por_id, resumen


def fila_horizontal(filas, entrada):
    filas_tabla = []
    for inicio in (0, 15):
        bloque = filas[inicio:inicio + 15]
        filas_tabla.extend([
            ("Paso", *(f"T{f['Paso']}" for f in bloque)),
            ("Página", *(f["Pagina"] for f in bloque)),
            ("Op.", *(OP[f["Operacion"]] for f in bloque)),
        ])
        if entrada:
            continue
        for marco in ("M1", "M2", "M3"):
            celdas = []
            for j, f in enumerate(bloque, inicio):
                valor = f[marco]
                cargada = (f["Resultado"] == "F" and valor == f["Pagina"]
                           and (j == 0 or filas[j - 1][marco] != valor))
                celdas.append(f"**{valor}**" if cargada else normalizar_vacio(valor))
            filas_tabla.append((marco, *celdas))
        filas_tabla.append(("A/F", *(AF[f["Resultado"]] for f in bloque)))
    return filas_tabla


def normalizar_vacio(valor):
    return GUION if valor == "-" else valor


def vector(nombre, valor):
    return rf"(?P<{nombre}>{valor},{valor},{valor})"


NUM = r"[0-9]+"
PASO = r"(?:[0-9]+|-)"
BITS_R = rf"R=\[{vector('r', '[01]')}\]"
BITS_M = rf"M=\[{vector('m', '[01]')}\]"
TUU = rf"TUU=\[{vector('tuu', PASO)}\]"
PTR = r"ptr=(?P<ptr>M[1-3])"
LIMPIEZA = r"(?P<limpieza> \[reloj: R<-0\])?"
PATRONES_AUX = {
    "fifo": rf"cola=\[(?P<cola>{NUM}(?:,{NUM}){{0,2}})\]",
    "optimo": rf"prox=\[{vector('valores', r'(?:[0-9]+|--?)')}\](?: -> sale la mas lejana)?",
    "lru": rf"ult=\[{vector('valores', PASO)}\]",
    "reloj": rf"{BITS_R} {PTR}(?: \(2das oport\.: (?P<segundas>{NUM})\))?",
    "nru": rf"{BITS_R} {BITS_M}(?: clase=(?P<clase>[0-3]))?{LIMPIEZA}",
    "lfu": rf"frec=\[{vector('valores', NUM)}\]",
    "mfu": rf"frec=\[{vector('valores', NUM)}\]",
    "reloj_mejorado": rf"{BITS_R} {BITS_M} {PTR}(?: \(pasada (?P<pasada>[1-4])\))?",
    "aging": rf"reg=\[{vector('valores', r'(?:[01]{8}|-)')}\]",
    "working_set": (rf"{BITS_R} {TUU} t=(?P<tiempo>{NUM}){LIMPIEZA}"
                    rf"(?: (?P<regla>{'|'.join(map(re.escape, apa.REGLAS_WS))}))?"),
    "wsclock": rf"{BITS_R} {BITS_M} {TUU} {PTR}(?: escr\.prog=(?P<escrituras>[1-3]))?",
    "aleatorio": rf"x=(?P<x>{NUM})(?: -> x mod 3 = (?P<resto>[0-2]) \((?P<marco>M[1-3])\))?",
}


def valores_auxiliares(modulo, fila):
    aux = fila["Auxiliar"]
    match = re.fullmatch(PATRONES_AUX[modulo], aux)
    if not match:
        raise ValueError(f"{TRAZAS}: auxiliar de {modulo} en T{fila['Paso']} no reconocido: {aux!r}")
    grupos = match.groupdict()

    def marco_vector(nombre):
        return tuple(GUION if fila[marco] == "-" or valor == "-" else
                     ("N" if valor == "--" else valor)
                     for marco, valor in zip(apa.MARCOS, grupos[nombre].split(",")))

    def opcional(nombre):
        return grupos[nombre] or GUION

    if modulo == "fifo":
        return (", ".join(grupos["cola"].split(",")),)
    if "valores" in grupos:
        return marco_vector("valores")
    if modulo == "aleatorio":
        return (grupos["x"], opcional("resto"), opcional("marco"))
    r = marco_vector("r")
    m = marco_vector("m") if "m" in grupos else ()
    limpia_r = "Sí" if grupos.get("limpieza") else GUION
    if modulo == "reloj":
        return (*r, grupos["ptr"], opcional("segundas"))
    if modulo == "nru":
        return (*r, *m, opcional("clase"), limpia_r)
    if modulo == "reloj_mejorado":
        return (*r, *m, grupos["ptr"], opcional("pasada"))
    if modulo == "working_set":
        if grupos["tiempo"] != fila["Paso"]:
            raise ValueError(f"{TRAZAS}: TUU de Working Set con tic incorrecto en T{fila['Paso']}")
        return (*r, *marco_vector("tuu"), limpia_r, apa.REGLAS_WS.get(grupos["regla"], GUION))
    return (*r, *m, *marco_vector("tuu"), grupos["ptr"], opcional("escrituras"))


def tabla_traza(bloque, filas, modulo):
    originales = [l.split(maxsplit=8) for l in bloque.cuerpo if re.match(r"T\d+\s", l)]
    if len(originales) != 30:
        raise ValueError(f"Tabla {bloque.numero}: se esperaban 30 filas de referencia")
    resultado = []
    for f, original in zip(filas, originales):
        base = (f"T{f['Paso']}", f["Pagina"], f["Operacion"],
                *(normalizar_vacio(f[m]) for m in ("M1", "M2", "M3")),
                AF[f["Resultado"]], normalizar_vacio(f["Victima"]))
        if list(base) != original[:8]:
            raise ValueError(f"Tabla {bloque.numero}, {base[0]}: los datos del CSV difieren del PDF")
        resultado.append((*base[:2], OP[base[2]], *base[3:], *valores_auxiliares(modulo, f)))
    return resultado


def tabla_cronograma(bloque):
    filas = [("ID", "Fase y actividad", "Días", "Inicio", "Fin", "Recursos", "Pred.")]
    patron = re.compile(r"^(\d+) (.+?)\s+(\d+)\s+(\d\d/\d\d)\s+(\d\d/\d\d)\s+(I\d(?:–I\d|(?:, I\d)*))\s+(.+)$")
    for texto in bloque.cuerpo:
        if texto.startswith(("ID Fase", "*Continúa*", "*Tabla*")):
            continue
        if texto.startswith("**"):
            filas.append(("", texto, "", "", "", "", ""))
            continue
        partido = patron.fullmatch(texto)
        if partido:
            filas.append(partido.groups())
        elif re.match(r"^\d+ ", texto):
            raise ValueError(f"Tabla 1: fila de cronograma no reconocida: {texto}")
        else:
            id_, actividad, *datos = filas[-1]
            filas[-1] = (id_, contenido.unir((actividad, texto)), *datos)
    if [int(f[0]) for f in filas[1:] if f[0]] != list(range(1, 17)):
        raise ValueError("Tabla 1: deben aparecer las 16 actividades")
    return filas


def tabla_bits(bloque):
    filas = [("Acceso atendido", "Bit de referencia, si la política lo usa", "Bit de modificación")]
    for linea in bloque.cuerpo[1:]:
        primero, separador, ultimo = linea.partition("Queda en 1")
        if not separador:
            raise ValueError(f"Tabla 2: fila de bits no reconocida: {linea}")
        filas.append((primero.strip(), separador, ultimo.strip()))
    return filas


def tabla_resumen(bloque, resumen):
    filas = [("Puesto", "ID", "Algoritmo", "Fallos", "Aciertos", "Fallos (%)",
              "Escrituras", "Entrada/salida")]
    nombres = {}
    for linea in bloque.cuerpo[1:]:
        _, id_, nombre, *_ = re.split(r"\s{2,}", linea)
        nombres[int(id_)] = nombre
    orden = sorted(resumen, key=lambda r: (int(r["Fallos"]), int(r["ID"])))
    puestos = {f: str(i) for i, f in enumerate(sorted({int(r["Fallos"]) for r in orden}), 1)}
    for r in orden:
        f, e = int(r["Fallos"]), int(r["Escrituras_Disco"])
        filas.append((puestos[f], r["ID"], nombres[int(r["ID"])], str(f), r["Aciertos"],
                     r["Tasa_Fallos_Pct"].replace(".", ","), str(e), str(f + e)))
    return filas


def dibujar_figura_a1(resumen):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    datos = sorted(resumen, key=lambda r: (-int(r["Fallos"]), -int(r["ID"])))
    optimo = next(int(r["Fallos"]) for r in datos if r["ID"] == "2")
    nombres = list(contenido.NOMBRES)
    nombres[1], nombres[7] = "Óptimo (OPT)", "Reloj Mejorado"
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    fig.subplots_adjust(left=0.23, right=0.97, top=0.91, bottom=0.13)
    y = list(range(len(datos)))
    fallos = [int(r["Fallos"]) for r in datos]
    colores = ["#8a8984" if r["ID"] == "2" else "#2a78d6" for r in datos]
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.7)
    ax.barh(y, fallos, color=colores, height=0.62)
    for i, f in enumerate(fallos):
        porcentaje = f"{f / 30 * 100:.1f}".replace(".", ",")
        ax.text(f + 0.3, i, f"{f}  ({porcentaje} %)", va="center", fontsize=9)
    ax.axvline(optimo, color="#8a8984", linestyle=(0, (4, 3)), linewidth=1.2)
    ax.text(optimo + 0.2, len(datos) - 0.35, f"mínimo teórico = {optimo}", fontsize=8.5)
    ax.set_yticks(y, [nombres[int(r["ID"]) - 1] for r in datos])
    ax.set_xlim(0, 30)
    ax.set_xlabel("Fallos de página (de 30 referencias)")
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    fig.savefig(IMAGENES[14], dpi=230, bbox_inches="tight")
    plt.close(fig)

def xml(nombre, **atributos):
    nodo = OxmlElement(nombre)
    for clave, valor in atributos.items():
        nodo.set(qn(f"w:{clave}"), str(valor))
    return nodo


def campo(parrafo, instruccion, resultado=""):
    parrafo.add_run()._r.append(xml("w:fldChar", fldCharType="begin", dirty="true"))
    instruccion_xml = xml("w:instrText")
    instruccion_xml.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instruccion_xml.text = f" {instruccion} "
    parrafo.add_run()._r.append(instruccion_xml)
    parrafo.add_run()._r.append(xml("w:fldChar", fldCharType="separate"))
    if resultado:
        parrafo.add_run(resultado)
    parrafo.add_run()._r.append(xml("w:fldChar", fldCharType="end"))


MARCADO = re.compile(r"\*\*([^*]+)\*\*|\*([^*]+)\*|`([^`]+)`")
FORMULA = "(1 −p)tRAM + p tfallo"


def escribir(parrafo, texto, cursiva=False):
    def formato_normal(t):
        antes, tiene_formula, despues = t.partition(FORMULA)
        if antes:
            parrafo.add_run(antes)
        if tiene_formula:
            for valor, subindice in (("(1 − ", False), ("p", False), (")", False),
                                      ("t", False), ("RAM", True), (" + ", False),
                                      ("p", False), ("t", False), ("fallo", True)):
                run = parrafo.add_run(valor)
                run.italic = valor.strip() in ("p", "t", "RAM", "fallo")
                if subindice:
                    run.font.subscript = True
            if despues:
                parrafo.add_run(despues)

    for i, trozo in enumerate(MARCADO.split(texto)):
        if not trozo:
            continue
        estilo = i % 4
        if estilo == 0 and not cursiva:
            formato_normal(trozo)
        else:
            run = parrafo.add_run(trozo)
            if estilo == 1:
                run.bold = True
            if estilo == 2 or cursiva:
                run.italic = True
            if estilo == 3:
                run.font.name = "Consolas"


def configurar_fuente(estilo, nombre, puntos, negrita=False):
    estilo.font.name = nombre
    estilo.font.size = Pt(puntos)
    estilo.font.bold = negrita
    estilo.font.italic = False
    estilo.font.color.rgb = RGBColor(0, 0, 0)
    propiedades = estilo.element.get_or_add_rPr()
    fuentes = propiedades.rFonts
    for clave in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme", "csTheme"):
        fuentes.attrib.pop(qn(f"w:{clave}"), None)
    for clave in ("ascii", "hAnsi", "eastAsia", "cs"):
        fuentes.set(qn(f"w:{clave}"), nombre)
    idioma = propiedades.find(qn("w:lang"))
    if idioma is None:
        idioma = xml("w:lang")
        propiedades.append(idioma)
    idioma.set(qn("w:val"), "es-PE")


def configurar_documento(doc):
    seccion = doc.sections[0]
    seccion.page_width, seccion.page_height = Inches(8.5), Inches(11)
    seccion.top_margin = seccion.bottom_margin = Cm(2.54)
    seccion.left_margin = seccion.right_margin = Cm(2.54)
    seccion.header_distance = Cm(1.27)
    folio = seccion.header.paragraphs[0]
    folio.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    folio.paragraph_format.first_line_indent = Pt(0)
    campo(folio, "PAGE", "1")

    doc.core_properties.title = "Simulador de algoritmos de reemplazo de páginas"
    doc.core_properties.author = "Equipo de Sistemas Operativos, UNSAAC"
    doc.core_properties.language = "es-PE"
    normal = doc.styles["Normal"]
    configurar_fuente(normal, "Times New Roman", 12)
    fmt = normal.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt.first_line_indent = Cm(1.27)
    fmt.line_spacing = 1.15
    fmt.space_before = fmt.space_after = Pt(0)
    for i in range(1, 4):
        estilo = doc.styles[f"Heading {i}"]
        configurar_fuente(estilo, "Times New Roman", 12, True)
        estilo.font.italic = i == 3
        estilo.paragraph_format.alignment = (WD_ALIGN_PARAGRAPH.CENTER if i == 1
                                              else WD_ALIGN_PARAGRAPH.LEFT)
        estilo.paragraph_format.first_line_indent = Pt(0)
        estilo.paragraph_format.keep_with_next = True
        estilo.paragraph_format.space_before = Pt(12)
        estilo.paragraph_format.space_after = Pt(6)
    # En el nivel 4, el rótulo va en negrita y el resto del párrafo en redonda.
    estilo = doc.styles["Heading 4"]
    configurar_fuente(estilo, "Times New Roman", 12)
    fmt = estilo.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt.first_line_indent = Cm(1.27)
    fmt.line_spacing = 1.15
    fmt.space_before = fmt.space_after = Pt(0)
    fmt.keep_with_next = False
    titulo = doc.styles["Title"]
    configurar_fuente(titulo, "Times New Roman", 12, True)
    ppr_titulo = titulo.element.get_or_add_pPr()
    for borde in ppr_titulo.findall(qn("w:pBdr")):
        ppr_titulo.remove(borde)
    for nombre, fuente, tam, negrita in (
        ("Epígrafe APA", "Times New Roman", 12, False),
        ("Nota APA", "Times New Roman", 10, False),
        ("Referencia", "Times New Roman", 12, False),
        ("Listado C", "Consolas", 7.5, False),
        ("Comandos", "Consolas", 9, False),
        ("Índice", "Times New Roman", 12, True),
    ):
        estilo = doc.styles.add_style(nombre, WD_STYLE_TYPE.PARAGRAPH)
        estilo.base_style = normal
        configurar_fuente(estilo, fuente, tam, negrita)
    for nombre in ("Epígrafe APA", "Nota APA", "Listado C", "Comandos", "Índice"):
        fmt = doc.styles[nombre].paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt.first_line_indent = Pt(0)
        fmt.line_spacing = 1.0
    doc.styles["Índice"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Epígrafe APA"].paragraph_format.keep_with_next = True
    doc.styles["Epígrafe APA"].paragraph_format.space_after = Pt(3)
    doc.styles["Nota APA"].paragraph_format.keep_together = True
    doc.styles["Nota APA"].paragraph_format.space_after = Pt(12)
    doc.styles["Referencia"].paragraph_format.left_indent = Cm(1.27)
    doc.styles["Referencia"].paragraph_format.first_line_indent = Cm(-1.27)
    estilo_codigo = doc.styles["Listado C"].paragraph_format
    estilo_codigo.space_after = Pt(0)
    estilo_codigo.widow_control = False
    estilo_codigo.keep_with_next = False
    estilo_comandos = doc.styles["Comandos"].paragraph_format
    estilo_comandos.left_indent = Cm(0.75)
    estilo_comandos.space_after = Pt(6)
    estilo_comandos.keep_together = True
    doc.settings.element.insert_element_before(xml("w:updateFields", val="true"),
                                               "w:hdrShapeDefaults", "w:compat")
    doc.settings.element.insert_element_before(xml("w:autoHyphenation", val="false"),
                                               "w:consecutiveHyphenLimit", "w:hyphenationZone",
                                               "w:doNotHyphenateCaps", "w:characterSpacingControl",
                                               "w:updateFields", "w:compat")
    return (seccion.page_width - seccion.left_margin - seccion.right_margin) // 635


def imagen(parrafo, ruta, ancho_max, alto_max, alternativo):
    # Las dos dimensiones mantienen la proporción incluso si el PNG declara otro DPI.
    with Image.open(ruta) as img:
        ancho, alto = img.size
    escala = min(ancho_max / ancho, alto_max / alto)
    inline = parrafo.add_run().add_picture(str(ruta), width=int(ancho * escala),
                                            height=int(alto * escala))
    inline._inline.docPr.set("descr", alternativo)


def portada(doc, cubierta):
    def centrado(texto, estilo="Normal"):
        p = doc.add_paragraph(style=estilo)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        escribir(p, texto)
        return p

    for texto in cubierta[:4]:
        centrado(texto)
    escudo = centrado("")
    escudo.paragraph_format.space_before = Pt(12)
    escudo.paragraph_format.space_after = Pt(12)
    imagen(escudo, ESCUDO, Cm(3.4), Cm(3.5), "Escudo de la UNSAAC")
    centrado("Proyecto semestral")
    titulo = " ".join(contenido.plano(t) for t in cubierta[5:8]).strip("“”")
    p = centrado(titulo, "Title")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(20)
    for nombre in cubierta[11:16]:
        centrado(nombre)
    centrado("Curso: Sistemas Operativos").paragraph_format.space_before = Pt(12)
    centrado("Docente: Ing. Emilio Palomino Olivera")
    centrado(cubierta[16]).paragraph_format.space_before = Pt(12)
    centrado(cubierta[17])


def nueva_lista(doc, viñetas):
    raiz = doc.part.numbering_part.element
    ids = [int(n.get(qn("w:abstractNumId"))) for n in raiz.findall(qn("w:abstractNum"))]
    abstracto = max(ids, default=-1) + 1
    definicion = xml("w:abstractNum", abstractNumId=abstracto)
    definicion.append(xml("w:multiLevelType", val="singleLevel"))
    nivel = xml("w:lvl", ilvl=0)
    nivel.append(xml("w:start", val=1))
    nivel.append(xml("w:numFmt", val="bullet" if viñetas else "decimal"))
    nivel.append(xml("w:lvlText", val="•" if viñetas else "%1."))
    nivel.append(xml("w:lvlJc", val="left"))
    ppr = xml("w:pPr")
    tabs = xml("w:tabs")
    tabs.append(xml("w:tab", val="num", pos=380))
    ppr.append(tabs)
    ppr.append(xml("w:ind", left=380, hanging=280))
    nivel.append(ppr)
    definicion.append(nivel)
    raiz.insert_element_before(definicion, "w:num")
    return raiz.add_num(abstracto).numId


def parrafo_lista(doc, texto, ident):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Twips(380)
    p.paragraph_format.first_line_indent = Twips(-280)
    p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)
    num = p._p.get_or_add_pPr().get_or_add_numPr()
    num.get_or_add_ilvl().val = 0
    num.get_or_add_numId().val = ident
    escribir(p, texto)


def epigrafe(doc, bloque):
    p = doc.add_paragraph(style="Epígrafe APA")
    p.paragraph_format.space_before = Pt(12)
    clase = bloque.tipo.capitalize()
    etiqueta = contenido.etiqueta(bloque.tipo, bloque.numero)
    prefijo = "A" if etiqueta.startswith("A") else ""
    p.add_run(f"{clase} {prefijo}").bold = True
    campo(p, f"SEQ {clase}{prefijo} \\* ARABIC", etiqueta.removeprefix(prefijo))
    for r in p.runs:
        r.bold = True
    p = doc.add_paragraph(style="Epígrafe APA")
    escribir(p, bloque.texto, cursiva=True)


def nota(doc, texto):
    escribir(doc.add_paragraph(style="Nota APA"), texto)


def anchos_proporcionales(total, proporciones):
    anchos = [round(total * p / sum(proporciones)) for p in proporciones]
    anchos[-1] += total - sum(anchos)
    return anchos


def rotular_celda(celda, valor, tam, izquierda=False, negrita=False):
    p = celda.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if izquierda else WD_ALIGN_PARAGRAPH.CENTER
    fmt = p.paragraph_format
    fmt.first_line_indent = Pt(0)
    fmt.space_before = fmt.space_after = Pt(0)
    fmt.line_spacing = 1.0
    fmt.widow_control = False
    escribir(p, valor)
    for r in p.runs:
        r.font.size = Pt(tam)
        if negrita:
            r.bold = True


def linea_bajo_celda(celda, grosor):
    pr = celda._tc.get_or_add_tcPr()
    bordes = pr.find(qn("w:tcBorders"))
    if bordes is None:
        bordes = xml("w:tcBorders")
        pr.insert_element_before(bordes, "w:shd", "w:tcMar", "w:vAlign")
    bordes.append(xml("w:bottom", val="single", sz=grosor, color="000000"))


def encabezado_agrupado(tabla, grupos, tam, columnas_texto):
    superior, inferior = tabla.rows[0].cells, tabla.rows[1].cells
    j = 0
    for titulo, subcolumnas in grupos:
        if subcolumnas:
            ultimo = j + len(subcolumnas) - 1
            celda = superior[j].merge(superior[ultimo])
            rotular_celda(celda, titulo, tam, negrita=True)
            linea_bajo_celda(celda, 4)
            for k, subtitulo in enumerate(subcolumnas, j):
                rotular_celda(inferior[k], subtitulo, tam, negrita=True)
                linea_bajo_celda(inferior[k], 6)
            j = ultimo + 1
        else:
            celda = superior[j].merge(inferior[j])
            rotular_celda(celda, titulo, tam, izquierda=j in columnas_texto, negrita=True)
            linea_bajo_celda(celda, 6)
            j += 1


def tabla_word(doc, filas, ancho, proporciones, tam, modo="normal", grupos=(),
               columnas_texto=()):
    if any(len(fila) != len(proporciones) for fila in filas):
        raise ValueError("Las filas no coinciden con el número de columnas de la tabla")
    tabla = doc.add_table(rows=0, cols=len(proporciones))
    tabla.alignment = WD_TABLE_ALIGNMENT.LEFT
    tabla.autofit = False
    anchos = anchos_proporcionales(ancho, proporciones)
    izquierda = {0, *columnas_texto}
    pr = tabla._tbl.tblPr
    w = pr.find(qn("w:tblW"))
    w.set(qn("w:w"), str(ancho))
    w.set(qn("w:type"), "dxa")
    bordes = xml("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        if lado in ("top", "bottom"):
            bordes.append(xml(f"w:{lado}", val="single", sz=6, color="000000"))
        else:
            bordes.append(xml(f"w:{lado}", val="nil"))
    pr.insert_element_before(bordes, "w:tblLayout", "w:tblLook")
    margenes = xml("w:tblCellMar")
    for lado in ("top", "bottom", "left", "right"):
        medida = 12 if lado in ("top", "bottom") else (23 if modo in ("horizontal", "traza") else 44)
        margenes.append(xml(f"w:{lado}", w=medida, type="dxa"))
    pr.insert_element_before(margenes, "w:tblLook")
    for col, medida in zip(tabla.columns, anchos):
        col.width = Twips(medida)

    if grupos:
        for _ in range(2):
            fila = tabla.add_row()
            trpr = fila._tr.get_or_add_trPr()
            trpr.append(xml("w:cantSplit"))
            trpr.append(xml("w:tblHeader"))
        encabezado_agrupado(tabla, grupos, tam, izquierda)
    for i, datos in enumerate(filas):
        fila = tabla.add_row()
        trpr = fila._tr.get_or_add_trPr()
        trpr.append(xml("w:cantSplit"))
        if not grupos and i == 0:
            trpr.append(xml("w:tblHeader"))
        cab = (not grupos and i == 0) or (modo == "horizontal" and datos[0] == "Paso")
        fase = modo == "cronograma" and i > 0 and not datos[0]
        if fase:
            celdas = fila.cells
            celda = celdas[0].merge(celdas[-1])
            celda.text = ""
            rotular_celda(celda, datos[1], tam, izquierda=True, negrita=True)
            continue
        for j, (celda, valor, medida) in enumerate(zip(fila.cells, datos, anchos)):
            celda.width = Twips(medida)
            if cab:
                linea_bajo_celda(celda, 6)
            if modo == "horizontal" and j > 0 and valor.startswith("**"):
                celda._tc.get_or_add_tcPr().append(xml("w:shd", val="clear", fill="F0F0F0"))
            rotular_celda(celda, valor, tam, izquierda=j in izquierda, negrita=cab)

    # Incluir los párrafos físicos de las continuaciones de celdas combinadas.
    # La última fila también queda enlazada con la nota que sigue a la tabla.
    for parrafo in tabla._tbl.iter(qn("w:p")):
        parrafo.get_or_add_pPr().get_or_add_keepNext().val = True


# Anchos relativos por grupo auxiliar. Los grupos por marco se dividen en tercios.
ANCHOS_AUX = {
    "fifo": (42,), "optimo": (30,), "lru": (30,), "reloj": (24, 15, 16),
    "nru": (19, 19, 9, 15), "lfu": (30,), "mfu": (30,),
    "reloj_mejorado": (19, 19, 15, 9), "aging": (47,),
    "working_set": (15, 18, 12, 19), "wsclock": (12, 12, 13, 10, 13),
    "aleatorio": (19, 14, 12),
}


def agregar_tabla(doc, b, ancho, trazas, resumen):
    n = b.numero
    epigrafe(doc, b)
    if n == 1:
        tabla_word(doc, tabla_cronograma(b), ancho, (6, 39, 7, 10, 10, 17, 11), 9,
                   "cronograma", columnas_texto=(1, 5))
    elif n == 2:
        tabla_word(doc, tabla_bits(b), ancho, (42, 31, 27), 10, columnas_texto=(1, 2))
    elif n == 3 or 4 <= n <= 26 and n % 2 == 0:
        filas = trazas[1 if n == 3 else (n - 2) // 2]
        tabla_word(doc, fila_horizontal(filas, n == 3), ancho,
                   (11, *([5.93] * 15)), 8, "horizontal")
    elif 5 <= n <= 27:
        id_algoritmo = (n - 3) // 2
        modulo = contenido.ALGORITMOS[id_algoritmo - 1]
        variables = apa.COLUMNAS[modulo]
        grupos = CAB_TRAZA + tuple(
            ("Segundas oport." if titulo == "Segundas oportunidades" else titulo, sub)
            for titulo, sub in variables
        )
        pesos = tuple(peso / (len(sub) or 1)
                      for peso, (_, sub) in zip(ANCHOS_AUX[modulo], variables)
                      for _ in range(len(sub) or 1))
        texto = {"fifo": (8,), "working_set": (15,)}.get(modulo, ())
        tabla_word(doc, tabla_traza(b, trazas[id_algoritmo], modulo), ancho,
                   (6, 7, 5, 4, 4, 4, 5, 5, *pesos),
                   7.5 if modulo == "wsclock" else 8, "traza", grupos, texto)
    elif n == 28:
        tabla_word(doc, tabla_resumen(b, resumen), ancho,
                   (8, 5, 22, 9, 10, 13, 15, 18), 10, columnas_texto=(2,))
    elif n == 29:
        tabla_word(doc, contenido.UMBRAL, ancho, (35, 20, 20, 25), 10)
    elif n == 30:
        cab = ("Algoritmo", "Criterio", "Fuente original", "Explicación en libro", "Motivo de elección")
        tabla_word(doc, (cab, *apa.TABLA_SELECCION), ancho, (14, 21, 18, 22, 25),
                   9, columnas_texto=(1, 2, 3, 4))
    else:
        raise ValueError(f"Tabla inesperada: {n}")
    nota(doc, b.nota)

def partir_linea_codigo(linea, limite):
    sangria = len(linea) - len(linea.lstrip(" "))
    continuacion = " " * (sangria + 8)
    while len(linea) > limite:
        inicio = len(linea) - len(linea.lstrip(" "))
        corte = linea.rfind(" ", inicio + 1, limite + 1)
        # Al cortar en «, » la coma queda al final. Sin espacios, se divide
        # solo la presentación del token y se conservan sus caracteres.
        if corte >= 0:
            yield linea[:corte]
            resto = linea[corte + 1:]
        else:
            yield linea[:limite]
            resto = linea[limite:]
        linea = continuacion + resto
    yield linea


def codigo(doc, texto):
    limite = int(((8.5 - 2) * 72) / (7.5 * 0.55))
    for linea in texto.expandtabs(4).splitlines():
        p = doc.add_paragraph(style="Listado C")
        for i, fragmento in enumerate(partir_linea_codigo(linea, limite)):
            if i:
                p.add_run().add_break()
            p.add_run(fragmento)


def generar(texto):
    verificar_archivos(texto)
    cubierta, bloques = contenido.leer(texto)
    trazas, resumen = cargar_datos()
    for tipo, cuerpo, anexo in (("figura", 13, 8), ("tabla", 28, 2)):
        numeros = [contenido.etiqueta(tipo, b.numero) for b in bloques if b.tipo == tipo]
        esperados = [str(n) for n in range(1, cuerpo + 1)] + [f"A{n}" for n in range(1, anexo + 1)]
        if numeros != esperados:
            raise ValueError(f"Numeración incompleta para {tipo}: {numeros}")
    citados = set()
    for b in bloques:
        if b.tipo in ("texto", "encabezado", "lista"):
            for tipo, primero, segundo in re.findall(
                    r"\b(Tablas?|Figuras?) (A?\d+)\b(?: y (A?\d+)\b)?", b.texto):
                singular = tipo.rstrip("s").lower()
                citados.add((singular, primero))
                if segundo:
                    citados.add((singular, segundo))
        elif b.tipo in ("tabla", "figura"):
            numero = contenido.etiqueta(b.tipo, b.numero)
            if (b.tipo, numero) not in citados:
                raise ValueError(f"Falta mencionar {b.tipo} {numero} antes de su epígrafe")
    dibujar_figura_a1(resumen)

    doc = Document()
    ancho = configurar_documento(doc)
    portada(doc, cubierta)
    numeracion = None
    anterior = ""
    pendientes = iter(bloques)
    for b in pendientes:
        if b.tipo == "lista":
            viñeta = b.texto.startswith("• ")
            numero = 1 if viñeta else int(b.texto.split(".", 1)[0])
            if anterior != "lista" or not viñeta and numero == 1:
                numeracion = nueva_lista(doc, viñeta)
            parrafo_lista(doc, contenido.LISTA.sub("", b.texto, count=1), numeracion)
        elif b.tipo == "titulo":
            t = b.texto
            if b.numero == 25:
                subtitulo = next(pendientes, None)
                if subtitulo is None or subtitulo.tipo != "titulo" or subtitulo.numero != 17:
                    raise ValueError(f"Falta el título de {t}")
                p = doc.add_paragraph(t, style="Heading 1")
                p.add_run().add_break()
                p.add_run(subtitulo.texto)
                p.paragraph_format.page_break_before = True
            else:
                match = re.match(r"[12AB](?:\.\d+){1,2}(?= )", t)
                nivel = ((2 if match[0].count(".") == 1 else 3) if match else
                         (1 if b.numero == 17 else 3))
                p = doc.add_paragraph(t, style=f"Heading {nivel}")
                p.paragraph_format.page_break_before = (
                    bool(re.match(r"2\.3\.(?:[2-9]|1[0-3]) ", t))
                    or t in ("Introducción", "Referencias", "A.6 Conclusiones")
                )
                if t.startswith("B."):
                    for run in p.runs:
                        run.font.size = Pt(12)
                        run.bold = True
        elif b.tipo == "tabla":
            agregar_tabla(doc, b, ancho, trazas, resumen)
        elif b.tipo == "figura":
            epigrafe(doc, b)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_after = Pt(3)
            imagen(p, IMAGENES[b.numero], Twips(ancho), Cm({12: 3.7, 13: 3.3}.get(b.numero, 4.2) if 2 <= b.numero <= 13 else 17),
                   b.texto)
            nota(doc, b.nota)
        elif b.tipo == "codigo":
            doc.add_paragraph(b.texto, style="Comandos")
        elif b.tipo == "modulo":
            codigo(doc, MODULOS[b.texto].read_text(encoding="utf-8-sig"))
        else:
            estilos = {"referencia": "Referencia", "encabezado": "Heading 4"}
            p = doc.add_paragraph(style=estilos.get(b.tipo, "Normal"))
            if b.tipo == "encabezado" and b.texto.startswith("**Procedimiento.**"):
                p.paragraph_format.keep_with_next = True
            escribir(p, b.texto)
        if b.tipo == "texto" and anterior in ("texto", "titulo"):
            # El índice va al terminar la introducción, como en el PDF base.
            if b.texto.startswith("Este proyecto implementa"):
                p = doc.add_paragraph("Índice", style="Índice")
                p.paragraph_format.page_break_before = True
                p.paragraph_format.keep_with_next = True
                campo(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z')
        anterior = b.tipo
    doc.save(str(SALIDA))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texto", type=Path, default=contenido.TEXTO_BASE,
                        help="ruta alternativa del texto extraído del PDF")
    args = parser.parse_args()
    try:
        global Document, WD_STYLE_TYPE, WD_TABLE_ALIGNMENT, WD_ALIGN_PARAGRAPH
        global OxmlElement, qn, Cm, Inches, Pt, RGBColor, Twips, Image
        from docx import Document
        from docx.enum.style import WD_STYLE_TYPE
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Cm, Inches, Pt, RGBColor, Twips
        from PIL import Image

        generar(args.texto)
    except (ImportError, OSError, ValueError, KeyError) as error:
        print(f"No se pudo generar el informe: {error}", file=sys.stderr)
        return 1
    print(f"Informe generado: {SALIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
