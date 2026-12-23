#!/usr/bin/env python3
"""Reconstruye el informe en Word. Requiere python-docx 1.x y matplotlib."""
import argparse
import csv
from pathlib import Path
import re
import sys

import contenido_informe_4 as contenido

RAIZ = Path(__file__).resolve().parents[1]
FIGURAS = RAIZ / "informe" / "figuras"
SALIDA = RAIZ / "Informe_UNSAAC_Reemplazo_de_Paginas_v2.docx"
TRAZAS = RAIZ / "resultados" / "trazas_3marcos.csv"
RESUMEN = RAIZ / "resultados" / "resumen_3marcos.csv"
CAPTURAS = ("web_paso_a_paso", "web_decision_reloj_t18",
            "web_decision_wsclock_t27", "web_comparar")
IMAGENES = {n: FIGURAS / f"fig{n:02}.png" for n in range(1, 18)}
IMAGENES[14] = RAIZ / "graficas" / "g1_fallos_por_algoritmo.png"
IMAGENES.update({n: RAIZ / "docs" / "img" / f"{nombre}.png"
                 for n, nombre in enumerate(CAPTURAS, 18)})
ESCUDO = FIGURAS / "escudo.png"
MODULOS = {m: RAIZ / "src" / "algoritmos" / f"{m}.c" for m in contenido.ALGORITMOS}
OP = {"R": "L", "W": "E"}
AF = {"H": "A", "F": "F"}
GUION = "—"
CAB_TRAZA = ("Paso", "Pág.", "Op.", "M1", "M2", "M3", "A/F", "Sale",
             "Estado auxiliar o criterio de elección")


def verificar_archivos(texto):
    entradas = [texto, TRAZAS, RESUMEN, ESCUDO, *MODULOS.values()]
    entradas.extend(ruta for n, ruta in IMAGENES.items() if n not in (5, 15))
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


def normalizar_auxiliar(csv_aux, pdf_aux):
    ajustado = (csv_aux.replace("2das oport.", "segundas oport.")
                .replace(" -> ", " →").replace("<-", "←")
                .replace("la mas", "la más"))
    pdf_aux = re.sub(r" {2,}", " ", pdf_aux)
    # Se conserva la redacción del PDF incluso si cambia alguna etiqueta auxiliar.
    return ajustado if ajustado == pdf_aux else pdf_aux


def tabla_traza(bloque, filas):
    originales = [l.split(maxsplit=8) for l in bloque.cuerpo if re.match(r"T\d+\s", l)]
    if len(originales) != 30:
        raise ValueError(f"Tabla {bloque.numero}: se esperaban 30 filas de referencia")
    resultado = [CAB_TRAZA]
    for f, original in zip(filas, originales):
        base = (f"T{f['Paso']}", f["Pagina"], f["Operacion"],
                *(normalizar_vacio(f[m]) for m in ("M1", "M2", "M3")),
                AF[f["Resultado"]], normalizar_vacio(f["Victima"]))
        if list(base) != original[:8]:
            raise ValueError(f"Tabla {bloque.numero}, {base[0]}: los datos del CSV difieren del PDF")
        auxiliar = normalizar_auxiliar(f["Auxiliar"], original[8])
        resultado.append((*base[:2], OP[base[2]], *base[3:], auxiliar))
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
    filas = [tuple(re.split(r"\s{2,}", bloque.cuerpo[0]))]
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


def dibujar_figuras(resumen):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    # Desempates según el orden de la Figura 15 original.
    orden_original = [2, 6, 11, 8, 10, 5, 12, 3, 9, 4, 1, 7]
    orden = sorted(resumen, key=lambda r: (int(r["Fallos"]) + int(r["Escrituras_Disco"]),
                                          orden_original.index(int(r["ID"]))))
    fig, ax = plt.subplots(figsize=(9.2, 4.7))
    fig.subplots_adjust(left=0.25, right=0.97, top=0.86, bottom=0.14)
    y = list(range(len(orden)))
    fallos = [int(r["Fallos"]) for r in orden]
    escrituras = [int(r["Escrituras_Disco"]) for r in orden]
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.7)
    ax.barh(y, fallos, color="#2a78d6", height=0.60, label="Cargas por fallo")
    ax.barh(y, escrituras, left=fallos, color="#eb6834", height=0.60, label="Escrituras")
    nombres = {"Optimo (OPT)": "Óptimo (OPT)"}
    ax.set_yticks(y, [nombres.get(r["Algoritmo"], r["Algoritmo"]) for r in orden])
    ax.invert_yaxis()
    for i, (f, e) in enumerate(zip(fallos, escrituras)):
        ax.text(f + e + 0.3, i, f"{f + e}  ({f}+{e})", va="center", fontsize=9)
    ax.set_xlim(0, 42)
    ax.set_xticks(range(0, 41, 5))
    ax.set_xlabel("Número de operaciones simuladas")
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    fig.legend(loc="upper center", bbox_to_anchor=(0.63, 0.98), ncols=2, frameon=False)
    fig.savefig(IMAGENES[15], dpi=230)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.2, 3.4))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set(xlim=(0.10, 9.30), ylim=(0.10, 3.50))
    ax.axis("off")
    azul, verde, violeta = "#285E76", "#27684D", "#654B87"
    estilo = {"fontfamily": "DejaVu Serif"}
    ax.text(0.35, 3.31, "T4 · Lectura de página 2   Marcos antes = [7, 0, 1].",
            color=azul, fontsize=13, **estilo)
    for x, y, nombre in ((2.85, 2.53, "M1 · página 7"), (4.62, 1.34, "M2 · página 0"),
                          (1.08, 1.34, "M3 · página 1")):
        ax.add_patch(FancyBboxPatch((x - 0.88, y - 0.31), 1.76, 0.62,
                     boxstyle="round,pad=0.04", facecolor="#EEF2F3", edgecolor="#8EAFC0"))
        ax.text(x, y + 0.10, nombre, ha="center", va="center", weight="bold",
                fontsize=11, **estilo)
        ax.text(x, y - 0.15, "R: 1 → 0", ha="center", va="center", fontsize=11,
                color=violeta, **estilo)
    for inicio, fin, radio in (((3.76, 2.43), (4.57, 1.70), -0.22),
                                ((3.68, 1.23), (2.02, 1.23), -0.26),
                                ((1.13, 1.70), (1.93, 2.43), -0.22)):
        ax.add_patch(FancyArrowPatch(inicio, fin, connectionstyle=f"arc3,rad={radio}",
                     arrowstyle="-|>", mutation_scale=13, linewidth=1.5, color=azul))
    ax.text(4.66, 2.18, "avanza", fontsize=9, **estilo)
    ax.text(2.85, 0.76, "segunda oportunidad", ha="center", fontsize=9, **estilo)
    ax.text(0.79, 2.18, "regresa", ha="center", fontsize=9, **estilo)
    ax.text(6.10, 2.16, "Regresa a M1 con R = 0.\nRetira 7. Carga 2 con R = 1.\nEl puntero continúa en M2.",
            fontsize=12, va="center", linespacing=1.55,
            bbox={"boxstyle": "round,pad=0.55", "fc": "#E8F0EC", "ec": "#82A998"}, **estilo)
    ax.text(0.35, 0.31, "Sale 7, entra 2   Marcos después = [2, 0, 1].",
            color=verde, fontsize=13, **estilo)
    fig.savefig(IMAGENES[5], dpi=230, bbox_inches="tight", pad_inches=0.02)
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
    seccion.top_margin = seccion.bottom_margin = Cm(2.5)
    seccion.left_margin = seccion.right_margin = Cm(2.5)
    seccion.footer_distance = Cm(1.25)
    seccion.different_first_page_header_footer = True
    pie = seccion.footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    campo(pie, "PAGE", "2")

    doc.core_properties.title = "Simulador de algoritmos de reemplazo de páginas"
    doc.core_properties.author = "Equipo de Sistemas Operativos, UNSAAC"
    doc.core_properties.language = "es-PE"
    normal = doc.styles["Normal"]
    configurar_fuente(normal, "Times New Roman", 12)
    fmt = normal.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.line_spacing = 1.15
    fmt.space_after = Pt(6)
    for i, puntos in enumerate((17, 14, 12), 1):
        estilo = doc.styles[f"Heading {i}"]
        configurar_fuente(estilo, "Times New Roman", puntos, True)
        estilo.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        estilo.paragraph_format.keep_with_next = True
        estilo.paragraph_format.space_before = Pt(10)
        estilo.paragraph_format.space_after = Pt(6)
    configurar_fuente(doc.styles["Title"], "Times New Roman", 17, True)
    for nombre, fuente, tam, negrita in (
        ("Rótulo", "Times New Roman", 12, True),
        ("Epígrafe APA", "Times New Roman", 11, False),
        ("Nota APA", "Times New Roman", 10, False),
        ("Referencia", "Times New Roman", 12, False),
        ("Listado C", "Consolas", 7.5, False),
        ("Comandos", "Consolas", 9, False),
        ("Índice", "Times New Roman", 17, True),
    ):
        estilo = doc.styles.add_style(nombre, WD_STYLE_TYPE.PARAGRAPH)
        estilo.base_style = normal
        configurar_fuente(estilo, fuente, tam, negrita)
    for nombre in ("Epígrafe APA", "Nota APA", "Listado C", "Comandos"):
        fmt = doc.styles[nombre].paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt.line_spacing = 1.0
    doc.styles["Epígrafe APA"].paragraph_format.keep_with_next = True
    doc.styles["Epígrafe APA"].paragraph_format.space_after = Pt(3)
    doc.styles["Nota APA"].paragraph_format.keep_together = True
    doc.styles["Rótulo"].paragraph_format.keep_with_next = True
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
    for i, texto in enumerate(cubierta[:5]):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(3)
        escribir(p, texto)
        for r in p.runs:
            r.font.size = Pt(14 if i == 0 else 11)
        if i == 3:
            escudo = doc.add_paragraph()
            escudo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            escudo.paragraph_format.space_before = Pt(12)
            escudo.paragraph_format.space_after = Pt(12)
            imagen(escudo, ESCUDO, Cm(3.4), Cm(3.5), "Escudo de la UNSAAC")
    p = doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(20)
    for i, linea in enumerate(cubierta[5:8]):
        if i:
            p.add_run().add_break()
        escribir(p, linea)
    propiedades = p._p.get_or_add_pPr()
    borde = xml("w:pBdr")
    for lado in ("top", "left", "bottom", "right"):
        borde.append(xml(f"w:{lado}", val="single", sz="9", space="8", color="263B51"))
    propiedades.insert_element_before(borde, "w:spacing", "w:ind", "w:jc")
    for i, texto in enumerate(cubierta[8:]):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i >= 8 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(2)
        if i < 8:
            p.paragraph_format.left_indent = Cm(1.5)
        elif i == 8:
            p.paragraph_format.space_before = Pt(20)
        escribir(p, texto)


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
    num = p._p.get_or_add_pPr().get_or_add_numPr()
    num.get_or_add_ilvl().val = 0
    num.get_or_add_numId().val = ident
    escribir(p, texto)


def epigrafe(doc, bloque):
    p = doc.add_paragraph(style="Epígrafe APA")
    clase = bloque.tipo.capitalize()
    p.add_run(clase + " ").bold = True
    campo(p, f"SEQ {clase} \\* ARABIC", str(bloque.numero))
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


def tabla_word(doc, filas, ancho, proporciones, tam, modo="normal"):
    if any(len(fila) != len(proporciones) for fila in filas):
        raise ValueError(f"Las filas no coinciden con las columnas de la tabla {filas[0]}")
    tabla = doc.add_table(rows=0, cols=len(proporciones))
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabla.autofit = False
    anchos = anchos_proporcionales(ancho, proporciones)
    pr = tabla._tbl.tblPr
    w = pr.find(qn("w:tblW"))
    w.set(qn("w:w"), str(ancho))
    w.set(qn("w:type"), "dxa")
    bordes = xml("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        bordes.append(xml(f"w:{lado}", val="single", sz="4", color="D3DFEA"))
    pr.insert_element_before(bordes, "w:tblLayout", "w:tblLook")
    margenes = xml("w:tblCellMar")
    for lado in ("top", "bottom", "left", "right"):
        lado_w = 14 if lado in ("top", "bottom") else (24 if modo == "horizontal" else 48)
        margenes.append(xml(f"w:{lado}", w=lado_w, type="dxa"))
    pr.insert_element_before(margenes, "w:tblLook")
    for col, medida in zip(tabla.columns, anchos):
        col.width = Twips(medida)
    compacta = modo in ("horizontal", "traza", "compacta")
    for i, datos in enumerate(filas):
        fila = tabla.add_row()
        trpr = fila._tr.get_or_add_trPr()
        trpr.append(xml("w:cantSplit"))
        if i == 0:
            trpr.append(xml("w:tblHeader"))
        cab = i == 0 or (modo == "horizontal" and datos[0] == "Paso")
        fase = modo == "cronograma" and i > 0 and not datos[0]
        if fase:
            celdas = fila.cells
            celda = celdas[0].merge(celdas[-1])
            # Un solo párrafo en la celda de fase, sin marcadores vacíos de la combinación.
            celda.text = ""
            datos = (datos[1],)
            celdas_fila = (celda,)
            medidas = (ancho,)
        else:
            celdas_fila, medidas = fila.cells, anchos
        for j, (celda, valor, medida) in enumerate(zip(celdas_fila, datos, medidas)):
            celda.width = Twips(medida)
            color = "DCEAF7" if cab or fase else ("F3F7FB" if i % 2 else "FFFFFF")
            if modo == "horizontal" and j > 0 and valor.startswith("**"):
                color = "B9DAF7"
            if ((modo == "horizontal" and datos[0] == "A/F" and j > 0)
                    or (modo == "traza" and i > 0 and j == 6)):
                color = "E2F1E3" if valor == "A" else "F8E0E1"
            tcpr = celda._tc.get_or_add_tcPr()
            tcpr.insert_element_before(xml("w:shd", val="clear", fill=color), "w:vAlign")
            p = celda.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if fase or (modo == "traza" and j == 8) or (modo == "cronograma" and j == 1):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if fase:
                p.paragraph_format.left_indent = Twips(anchos[0])
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = compacta or i == 0 or fase
            p.paragraph_format.widow_control = False
            escribir(p, valor)
            for r in p.runs:
                r.font.size = Pt(tam)
                if cab or fase:
                    r.bold = True


def agregar_tabla(doc, b, ancho, trazas, resumen):
    n = b.numero
    epigrafe(doc, b)
    if n == 1:
        tabla_word(doc, tabla_cronograma(b), ancho, (6, 39, 7, 10, 10, 17, 11), 9, "cronograma")
    elif n == 2:
        tabla_word(doc, tabla_bits(b), ancho, (42, 31, 27), 10, "compacta")
    elif n == 3 or 4 <= n <= 26 and n % 2 == 0:
        filas = trazas[1 if n == 3 else (n - 2) // 2]
        tabla_word(doc, fila_horizontal(filas, n == 3), ancho, (11, *([5.93] * 15)), 8, "horizontal")
    elif 5 <= n <= 27:
        tabla_word(doc, tabla_traza(b, trazas[(n - 3) // 2]), ancho,
                   (6, 5.5, 5, 5, 5, 5, 5, 5.5, 58), 8, "traza")
    elif n == 28:
        tabla_word(doc, tabla_resumen(b, resumen), ancho, (9, 6, 25, 10, 12, 16, 12, 10),
                   10, "compacta")
    elif n == 29:
        tabla_word(doc, contenido.UMBRAL, ancho, (35, 20, 20, 25), 10, "compacta")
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
    limite = int((16.6 / 2.54 * 72) / (7.5 * 0.55))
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
    for tipo, total in (("figura", 21), ("tabla", 29)):
        numeros = [b.numero for b in bloques if b.tipo == tipo]
        if numeros != list(range(1, total + 1)):
            raise ValueError(f"Numeración incompleta para {tipo}: {numeros}")
    dibujar_figuras(resumen)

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
                match = re.match(r"(?:[12]|A)(?:\.\d+){1,2}(?= )", t)
                nivel = ((2 if match[0].count(".") == 1 else 3) if match else
                         (1 if b.numero == 17 else 3))
                p = doc.add_paragraph(t, style=f"Heading {nivel}")
                p.paragraph_format.page_break_before = (
                    bool(re.match(r"2\.3\.(?:[2-9]|1[0-3]) ", t))
                    or t in ("Introducción", "Referencias bibliográficas", "A.6 Conclusiones",
                             "A.7 Código fuente")
                )
        elif b.tipo == "tabla":
            agregar_tabla(doc, b, ancho, trazas, resumen)
        elif b.tipo == "figura":
            epigrafe(doc, b)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_after = Pt(3)
            imagen(p, IMAGENES[b.numero], Twips(ancho), Cm({5: 4.0, 12: 3.4}.get(b.numero, 17)), b.texto)
            nota(doc, b.nota)
        elif b.tipo == "codigo":
            doc.add_paragraph(b.texto, style="Comandos")
        elif b.tipo == "modulo":
            codigo(doc, MODULOS[b.texto].read_text(encoding="utf-8-sig"))
        else:
            estilos = {"rotulo": "Rótulo", "referencia": "Referencia"}
            p = doc.add_paragraph(style=estilos.get(b.tipo, "Normal"))
            if b.tipo == "rotulo" and contenido.plano(b.texto).endswith(
                    (" · Traza detallada", "Estudiantes y códigos de recursos")):
                p.paragraph_format.page_break_before = True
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
