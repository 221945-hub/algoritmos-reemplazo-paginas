/*
 * app.js - Interfaz del simulador web (PASO 7)
 *
 * IMPORTANTE: este archivo NO implementa ningún algoritmo de reemplazo.
 * Todos los cálculos los hace el código C (src/algoritmos/*.c) compilado a
 * WebAssembly (motor.wasm). Aquí solo se leen entradas y se dibuja la traza.
 */
"use strict";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));
const esc = (valor) => String(valor).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const NO_APLICA = -1;
const ALG = { FIFO: 1, OPT: 2, LRU: 3, RELOJ: 4, NRU: 5, LFU: 6, MFU: 7,
  RELOJ_MEJORADO: 8, AGING: 9, WS: 10, WSCLOCK: 11, AZAR: 12 };
const EVENTO = { ACIERTO: 1, MARCO_LIBRE: 2, LIMPIEZA_R: 3, PASADA: 4,
  SEGUNDA_OPORTUNIDAD: 5, EN_VENTANA: 6, ESCRITURA_PROGRAMADA: 7, REVISADO: 8,
  COMPARA: 9, REFRESCA_TUU: 10, AZAR: 11, VICTIMA: 12, ESCRITURA_SALIDA: 13,
  CARGA: 14, TIC_AGING: 15, VUELTA_SIN_VICTIMA: 16 };
const CAMPOS_EVENTO = ["tipo", "marco", "pagina", "rAntes", "rDespues", "mAntes",
  "mDespues", "tAntes", "tDespues", "valor", "limite", "ptrAntes", "ptrDespues", "empate"];
const CAMPOS_ESTADO = ["r", "m", "tiempo", "frecuencia", "llegada", "registro", "proximo"];
const PARAMETROS = ["wsTau", "wsclockTau", "periodo", "bits", "semilla"];
const EXPORTACIONES = {
  numEventos: ["web_num_eventos", 1], evento: ["web_evento", 3],
  estado: ["web_estado", 3], puntero: ["web_puntero", 1],
  escriturasAcum: ["web_escrituras_acum", 1], parametro: ["web_parametro", 1],
};
const esReloj = (id) => [ALG.RELOJ, ALG.RELOJ_MEJORADO, ALG.WSCLOCK].includes(id);
const usaTuu = (id) => id === ALG.WS || id === ALG.WSCLOCK;
const nombreMarco = (k) => k < 0 ? "—" : `M${k + 1}`;
const nombrePaso = (t) => t < 0 ? "—" : `T${t}`;
const op = (w) => w ? "E" : "L";

let motor = null;      // funciones del módulo WebAssembly
let MAX_MARCOS = 8, MAX_REFS = 64;

const estado = {
  refs: [], ops: [], marcos: 3, algoritmo: 1,
  traza: null,         // resultado del algoritmo elegido
  paso: -1,            // -1 = antes de empezar
  detalle: -1,
  reproduciendo: false, temporizador: null,
  orden: { col: "fallos", asc: true },
};

/* ------------------------------------------------------------------ */
/* Carga del motor C                                                   */
/* ------------------------------------------------------------------ */
function cargarMotor() {
  const insignia = $("#estado-motor");
  if (location.protocol === "file:") {
    insignia.textContent = "Ábrelo con un servidor: make web-servir";
    insignia.classList.add("mal");
    mostrarError("El navegador no permite cargar WebAssembly desde un archivo local. " +
      "Ejecuta «make web-servir» en src/ y abre http://localhost:8000");
    return;
  }
  if (typeof crearMotor !== "function") {
    insignia.textContent = "Falta motor.js (ejecuta make web)";
    insignia.classList.add("mal");
    return;
  }
  crearMotor().then((M) => {
    if (Object.values(EXPORTACIONES).some(([nombre]) => typeof M[`_${nombre}`] !== "function")) {
      insignia.textContent = "Motor C desactualizado";
      insignia.classList.add("mal");
      mostrarError("El motor no exporta las funciones de detalle. Ejecuta «make web» en src/ y recarga la página.");
      return;
    }
    const f = (nombre, ret, args) => M.cwrap(nombre, ret, args);
    motor = {
      numAlgoritmos: f("web_num_algoritmos", "number", []),
      maxMarcos: f("web_max_marcos", "number", []),
      maxRefs: f("web_max_refs", "number", []),
      marcosOficial: f("web_marcos_oficial", "number", []),
      numRefsOficial: f("web_num_refs_oficial", "number", []),
      refOficial: f("web_ref_oficial", "number", ["number"]),
      escrituraOficial: f("web_escritura_oficial", "number", ["number"]),
      nombre: f("web_nombre_algoritmo", "string", ["number"]),
      responsable: f("web_responsable", "string", ["number"]),
      fijarRef: f("web_fijar_ref", null, ["number", "number"]),
      fijarEscritura: f("web_fijar_escritura", null, ["number", "number"]),
      simular: f("web_simular", "number", ["number", "number", "number"]),
      fallos: f("web_fallos", "number", []),
      aciertos: f("web_aciertos", "number", []),
      escrituras: f("web_escrituras", "number", []),
      marco: f("web_marco", "number", ["number", "number"]),
      cargado: f("web_marco_cargado", "number", ["number"]),
      victima: f("web_victima", "number", ["number"]),
    };
    for (const [clave, [nombre, n]] of Object.entries(EXPORTACIONES))
      motor[clave] = f(nombre, "number", Array(n).fill("number"));
    MAX_MARCOS = motor.maxMarcos();
    MAX_REFS = motor.maxRefs();
    insignia.textContent = "Motor C (WebAssembly) listo";
    insignia.classList.add("ok");
    iniciar();
  }).catch((e) => {
    insignia.textContent = "Error al cargar el motor";
    insignia.classList.add("mal");
    mostrarError("No se pudo cargar motor.wasm: " + e);
  });
}

/* Ejecuta un algoritmo en C y devuelve su traza como objeto JS */
function ejecutar(id, refs, ops, marcos, conDetalle = true) {
  refs.forEach((p, i) => { motor.fijarRef(i, p); motor.fijarEscritura(i, ops[i]); });
  if (motor.simular(id, refs.length, marcos) < 0) return null;
  const traza = { id, nombre: motor.nombre(id), fallos: motor.fallos(), aciertos: motor.aciertos(),
    escrituras: motor.escrituras(), marcos };
  if (!conDetalle) return traza;
  traza.parametros = Object.fromEntries(PARAMETROS.map((clave, i) => [clave, motor.parametro(i)]));
  traza.pasos = refs.map((pagina, i) => ({
    pagina, w: ops[i], cargado: motor.cargado(i), victima: motor.victima(i),
    puntero: motor.puntero(i), escrituras: motor.escriturasAcum(i),
    marcos: Array.from({ length: marcos }, (_, k) => ({
      pagina: motor.marco(i, k),
      ...Object.fromEntries(CAMPOS_ESTADO.map((clave, c) => [clave, motor.estado(i, c, k)])),
    })),
    eventos: Array.from({ length: motor.numEventos(i) }, (_, j) =>
      Object.fromEntries(CAMPOS_EVENTO.map((clave, c) => [clave, motor.evento(i, j, c)]))),
  }));
  return traza;
}

/* ------------------------------------------------------------------ */
/* Entradas                                                            */
/* ------------------------------------------------------------------ */
function mostrarError(msg) {
  const e = $("#error-entrada");
  e.textContent = msg || "";
  e.hidden = !msg;
}

function leerEntradas() {
  const texto = $("#in-cadena").value.trim();
  const partes = texto ? texto.split(/[\s,;]+/).filter(Boolean) : [];
  if (partes.length === 0) return "Escribe al menos una referencia.";
  if (partes.length > MAX_REFS) return `Máximo ${MAX_REFS} referencias (hay ${partes.length}).`;
  const refs = [];
  for (const p of partes) {
    if (!/^\d{1,3}$/.test(p)) return `«${p}» no es un número de página válido (0 a 999).`;
    refs.push(Number(p));
  }
  let opsTxt = $("#in-ops").value.replace(/[\s,;]/g, "").toUpperCase();
  if (opsTxt === "") opsTxt = "L".repeat(refs.length);
  if (!/^[LERW01]+$/.test(opsTxt)) return "Usa L/E, R/W o 0/1 para las operaciones.";
  if (opsTxt.length !== refs.length)
    return `Hay ${refs.length} referencias pero ${opsTxt.length} operaciones.`;
  estado.refs = refs;
  estado.ops = [...opsTxt].map((c) => Number(/[EW1]/.test(c)));
  $("#in-ops").value = estado.ops.map(op).join("");
  estado.marcos = Number($("#in-marcos").value);
  estado.algoritmo = Number($("#in-algoritmo").value);
  return null;
}

function escribirEntradas(refs, ops, marcos) {
  $("#in-cadena").value = refs.join(", ");
  $("#in-ops").value = ops.map(op).join("");
  if (marcos) $("#in-marcos").value = String(marcos);
}

function cargarPreset(nombre) {
  if (nombre === "oficial") {
    const n = motor.numRefsOficial();
    const refs = [], ops = [];
    for (let i = 0; i < n; i++) { refs.push(motor.refOficial(i)); ops.push(motor.escrituraOficial(i)); }
    escribirEntradas(refs, ops, motor.marcosOficial());
  } else if (nombre === "belady") {
    const refs = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5];
    escribirEntradas(refs, refs.map(() => 0), 3);
  } else {
    const n = 20 + Math.floor(Math.random() * 11);
    const refs = Array.from({ length: n }, () => Math.floor(Math.random() * 8));
    const ops = refs.map(() => (Math.random() < 0.3 ? 1 : 0));
    escribirEntradas(refs, ops);
  }
  recalcular();
}

/* ------------------------------------------------------------------ */
/* Vista paso a paso                                                   */
/* ------------------------------------------------------------------ */
const ocupa = (e) => `${nombreMarco(e.marco)} · página ${e.pagina}`;
const par = (e) => `(${e.rAntes}, ${e.mAntes})`;
const proximo = (v) => v === 0 ? "nunca" : nombrePaso(v);
const binario = (v, bits) => v.toString(2).padStart(bits, "0");
const tiempo = (id) => usaTuu(id) ? "TUU" : "Último uso";
const edad = (e, c, valor = e.valor) => {
  const tuu = e.tAntes >= 0 ? e.tAntes : c.antes?.tiempo;
  return tuu >= 0 ? `edad ${c.t} − ${tuu} = ${valor}` : `edad ${valor}`;
};
const avance = (e) => e.ptrDespues < 0 ? "" : e.ptrAntes === e.ptrDespues
  ? `. La manecilla queda en ${nombreMarco(e.ptrDespues)}`
  : `. La manecilla avanza de ${nombreMarco(e.ptrAntes)} a ${nombreMarco(e.ptrDespues)}`;

function transiciones(e, id) {
  return [["R", e.rAntes, e.rDespues], ["M", e.mAntes, e.mDespues],
    [tiempo(id), e.tAntes, e.tDespues, nombrePaso]].filter(([, , despues]) => despues >= 0)
    .map(([etiqueta, antes, despues, formato = String]) =>
      antes < 0 || antes === despues ? `${etiqueta} = ${formato(despues)}`
        : `${etiqueta} ${formato(antes)} → ${formato(despues)}`).join(", ");
}

const VIEJA_LIMPIA = 15, RESPALDO_LIMPIA = 16, RESPALDO_PUNTERO = 17;
const usos = (n) => `${n} ${n === 1 ? "uso" : "usos"}`;

function motivoRespaldo(e, c) {
  const marco = nombreMarco(e.marco);
  const cambios = [];
  for (const previo of c.eventos) {
    if (previo === e) break;
    if (previo.marco !== e.marco) continue;
    if (previo.tipo === EVENTO.ESCRITURA_PROGRAMADA)
      cambios.push("su escritura se programó en este mismo paso (M pasó de 1 a 0)");
    if (previo.tipo === EVENTO.SEGUNDA_OPORTUNIDAD)
      cambios.push(`la manecilla limpió su R en esta vuelta y actualizó el TUU a ${nombrePaso(previo.tDespues)}`);
  }
  const vuelta = `ningún marco cumplió R = 0, edad > τ (τ = ${c.wsclockTau}) y M = 0 durante la vuelta. Por eso se aplica el respaldo`;
  const resultado = e.valor === RESPALDO_LIMPIA
    ? `${marco} es el primer marco con (R, M) = (0, 0) desde la manecilla`
    : `ningún marco quedó en (0, 0) y se toma ${marco}, el marco bajo la manecilla`;
  const cambio = cambios.length ? `. ${marco} quedó en ${par(e)} porque ${cambios.join(" y ")}` : "";
  return `${vuelta}: ${resultado}${cambio}`;
}

// Los códigos del motor describen la decisión. Aquí solo se traducen.
const MOTIVOS = {
  1: (e) => `llegó primero (${nombrePaso(e.limite)})`,
  2: (e) => `su próximo uso es el más lejano (${proximo(e.limite)})`,
  3: () => "no vuelve a aparecer en la cadena (próximo uso: nunca)",
  4: (e) => `su último uso es el menos reciente (${nombrePaso(e.limite)})`,
  5: () => "es el primer marco que encuentra la manecilla con R = 0",
  6: (e) => `pertenece a la clase más baja, ${e.limite}, con (R, M) = ${par(e)}`,
  7: (e) => `tiene la menor frecuencia (${usos(e.limite)})`,
  8: (e) => `tiene la mayor frecuencia (${usos(e.limite)})`,
  9: () => "es el primer marco con (R, M) = (0, 0) en esa pasada",
  10: () => "es el primer marco con (R, M) = (0, 1) en esa pasada",
  11: (e, c) => `tiene el menor registro (${binario(e.limite, c.bits)})`,
  12: (e, c) => `es la primera página fuera de la ventana: R = 0 y ${edad(e, c, e.limite)} > τ = ${c.wsTau}`,
  13: (e, c) => `ninguna página queda fuera de la ventana y esta tiene R = 0 y la mayor edad (${edad(e, c, e.limite)} ≤ τ = ${c.wsTau})`,
  14: () => "todas tenían R = 1 y el respaldo selecciona M1",
  [VIEJA_LIMPIA]: (e, c) => `tiene R = 0, ${edad(e, c, e.limite)} > τ = ${c.wsclockTau} y M = 0 (vieja y limpia)`,
  [RESPALDO_LIMPIA]: motivoRespaldo,
  [RESPALDO_PUNTERO]: motivoRespaldo,
  18: () => "el generador pseudoaleatorio seleccionó su marco",
};

function motivo(e, c) {
  const razon = MOTIVOS[e.valor](e, c);
  if (e.empate !== 1) return razon;
  if ([ALG.NRU, ALG.LFU, ALG.MFU].includes(c.id))
    return `${razon}. Hubo empate y se eligió la llegada más antigua (FIFO)`;
  if ([ALG.OPT, ALG.AGING, ALG.LRU, ALG.WS].includes(c.id))
    return `${razon}. Hubo empate y se eligió el menor índice de marco`;
  return `${razon}. Hubo empate y se respetó el orden de recorrido`;
}

const CRITERIOS = {
  [ALG.FIFO]: (e) => `llegada = ${nombrePaso(e.valor)}; se busca la más antigua`,
  [ALG.OPT]: (e) => `próximo uso = ${proximo(e.valor)}; se busca el más lejano y «nunca» tiene prioridad`,
  [ALG.LRU]: (e) => `último uso = ${nombrePaso(e.valor)}; se busca el menos reciente`,
  [ALG.NRU]: (e) => `(R, M) = ${par(e)}, clase ${e.valor}; se busca la más baja`,
  [ALG.LFU]: (e) => `frecuencia = ${e.valor}; se busca la menor`,
  [ALG.MFU]: (e) => `frecuencia = ${e.valor}; se busca la mayor`,
  [ALG.AGING]: (e, c) => `registro = ${binario(e.valor, c.bits)}; se busca el menor`,
  [ALG.WS]: (e, c) => `R = 0 y ${edad(e, c)} ${e.valor > e.limite
    ? "> τ = " + e.limite + " (fuera de la ventana)"
    : "≤ τ = " + e.limite + " (dentro de la ventana, se considera su edad para el respaldo)"}`,
};

const REDACTORES = {
  [EVENTO.ACIERTO]: (e, c) => {
    const datos = [transiciones(e, c.id)];
    if (e.valor >= 0) datos.push(`frecuencia ${c.antes.frecuencia} → ${e.valor}`);
    return `${ocupa(e)}: acierto, la página ya está en memoria (${c.w ? "E, escritura" : "L, lectura"})${datos.filter(Boolean).length ? ". " + datos.filter(Boolean).join(", ") : ""}.`;
  },
  [EVENTO.MARCO_LIBRE]: (e) => `${nombreMarco(e.marco)} está vacío; se reserva para la carga.`,
  [EVENTO.LIMPIEZA_R]: (e, c) => `${ocupa(e)}: interrupción periódica (cada ${c.periodo} pasos). ${transiciones(e, c.id)}.`,
  [EVENTO.PASADA]: (e, c) => `Pasada ${e.valor} desde ${nombreMarco(e.ptrDespues >= 0 ? e.ptrDespues : c.puntero)}: se busca (R, M) = ${e.limite === 1 ? "(0, 0) y se conservan los bits" : "(0, 1) y se limpia R en los marcos descartados"}.`,
  [EVENTO.SEGUNDA_OPORTUNIDAD]: (e, c) => `${ocupa(e)}: R = ${e.rAntes} → segunda oportunidad. ${transiciones(e, c.id)}${avance(e)}.`,
  [EVENTO.EN_VENTANA]: (e, c) => `${ocupa(e)}: R = 0 y ${edad(e, c)} ≤ τ = ${e.limite}. Sigue dentro de la ventana${avance(e)}.`,
  [EVENTO.ESCRITURA_PROGRAMADA]: (e, c) => `${ocupa(e)}: R = 0 y ${edad(e, c)} > τ = ${e.limite}, pero M = ${e.mAntes} → se programa su escritura a disco. M ${e.mAntes} → ${e.mDespues}${avance(e)}.`,
  [EVENTO.REVISADO]: (e, c) => `${ocupa(e)}: (R, M) = ${par(e)}; se descarta al buscar ${c.id === ALG.WSCLOCK ? "(0, 0) en el respaldo" : c.parBuscado}${e.rAntes !== e.rDespues ? `. R ${e.rAntes} → ${e.rDespues}` : ""}${avance(e)}.`,
  [EVENTO.COMPARA]: (e, c) => `${ocupa(e)}: ${CRITERIOS[c.id](e, c)}${e.limite >= 0 && [ALG.NRU, ALG.LFU, ALG.MFU].includes(c.id) ? `. Llegada para desempatar: ${nombrePaso(e.limite)}` : ""}.`,
  [EVENTO.REFRESCA_TUU]: (e, c) => `${ocupa(e)}: R = 1 → se actualiza el TUU al paso actual. ${transiciones(e, c.id)}.`,
  [EVENTO.AZAR]: (e) => `El generador obtiene x = ${e.valor}. El resto de dividir x entre ${e.limite} es ${e.marco} (índice desde 0), que corresponde a ${nombreMarco(e.marco)}.`,
  [EVENTO.VICTIMA]: (e, c) => `${ocupa(e)}: se elige como víctima porque ${c.razon}.`,
  [EVENTO.ESCRITURA_SALIDA]: (e) => `${ocupa(e)}: M = ${e.mAntes} → se guarda en disco antes de liberar el marco. M ${e.mAntes} → ${e.mDespues}.`,
  [EVENTO.CARGA]: (e, c) => {
    const datos = [transiciones(e, c.id)];
    if (e.valor >= 0) datos.push(`frecuencia = ${e.valor}`);
    return `${ocupa(e)}: se carga en el marco (${c.w ? "E, escritura" : "L, lectura"})${datos.filter(Boolean).length ? ". " + datos.filter(Boolean).join(", ") : ""}${avance(e)}.`;
  },
  [EVENTO.TIC_AGING]: (e, c) => `${ocupa(e)}: el registro se desplaza a la derecha e inserta R = ${e.rAntes} a la izquierda. Registro ${binario(e.valor, c.bits)} → ${binario(e.limite, c.bits)}. R ${e.rAntes} → ${e.rDespues}.`,
  [EVENTO.VUELTA_SIN_VICTIMA]: () => "La vuelta completa terminó sin víctima. Se busca el primer marco con R = 0 y M = 0 desde la manecilla. Si ninguno cumple, se elige el marco bajo la manecilla.",
};

function reglas({ id, parametros: { wsTau, wsclockTau, periodo, bits, semilla } }) {
  const reglasPorAlgoritmo = {
    [ALG.FIFO]: ["Se registra el paso de llegada al cargar cada página.",
      "Con la memoria llena sale la página que llegó primero.", "Los aciertos conservan el orden de llegada."],
    [ALG.OPT]: ["Se consulta la cadena futura para obtener el próximo uso de cada página.",
      "Se elige la página cuyo próximo uso queda más lejos. Las páginas sin próximo uso tienen prioridad.",
      "En empate se elige el menor índice de marco."],
    [ALG.LRU]: ["Cada acceso actualiza el último uso al paso actual.",
      "Sale la página con la marca de último uso más antigua.", "En empate se elige el menor índice de marco."],
    [ALG.RELOJ]: ["Las cargas y aciertos ponen R = 1.",
      "Desde la manecilla, R = 1 da una segunda oportunidad: se limpia R y se avanza.",
      "El primer marco con R = 0 es la víctima. La manecilla queda en el siguiente."],
    [ALG.NRU]: [`Cada ${periodo} pasos, la interrupción limpia R antes del acceso.`,
      "Cada acceso pone R = 1. Una escritura pone M = 1.",
      "Las clases 0 a 3 corresponden a (0, 0), (0, 1), (1, 0) y (1, 1). Sale la clase menor.",
      "En empate sale la de llegada más antigua (FIFO)."],
    [ALG.LFU]: ["Una carga inicia la frecuencia en 1 y un acierto suma 1.",
      "Se elige la menor frecuencia.", "En empate sale la de llegada más antigua (FIFO)."],
    [ALG.MFU]: ["Una carga inicia la frecuencia en 1 y un acierto suma 1.",
      "Se elige la mayor frecuencia.", "En empate sale la de llegada más antigua (FIFO)."],
    [ALG.RELOJ_MEJORADO]: ["Las cargas y aciertos ponen R = 1. Una escritura pone M = 1.",
      "Desde la manecilla, la primera pasada busca (R, M) = (0, 0) y conserva los bits.",
      "La segunda busca (0, 1) y limpia R al descartar un marco. Se repiten las pasadas hasta elegir.",
      "Tras reemplazar, la manecilla queda en el marco siguiente."],
    [ALG.AGING]: [`Cada página empieza con un registro de ${bits} bits en cero. Un acceso pone R = 1.`,
      "Al final de cada paso se desplaza el registro a la derecha, se inserta R a la izquierda y se limpia R.",
      "Sale el registro más pequeño. En empate se elige el menor índice de marco."],
    [ALG.WS]: [`La ventana es τ = ${wsTau}. Cada ${periodo} pasos se limpia R antes del acceso.`,
      "Una carga pone R = 1 y TUU = t. Un acierto pone R = 1 y conserva TUU.",
      "En el barrido, si R = 1 se actualiza TUU a t. Si R = 0 se mide la edad t − TUU.",
      "Sale la primera página con R = 0 y edad > τ. El barrido sigue para actualizar los TUU.",
      "Si ninguna supera τ, sale la de mayor edad con R = 0 (primera en empate). Si todas tienen R = 1, sale M1."],
    [ALG.WSCLOCK]: [`La ventana es τ = ${wsclockTau}. Una carga o un acierto pone R = 1 y TUU = t. Una escritura pone M = 1.`,
      "Con la memoria llena se da hasta una vuelta desde la manecilla. Si R = 1, se limpia R, se actualiza TUU a t y se avanza.",
      "Si R = 0 y edad ≤ τ, se avanza. Si R = 0, edad > τ y M = 0, se elige ese marco.",
      "Si R = 0, edad > τ y M = 1, se programa la escritura, se limpia M, se cuenta una escritura y se avanza.",
      "Si la vuelta no da víctima, se elige el primer (R, M) = (0, 0) desde la manecilla. Si no hay ninguno, se elige el marco bajo la manecilla.",
      "Tras reemplazar, la manecilla queda en el marco siguiente."],
    [ALG.AZAR]: [`El generador comienza con la semilla ${semilla}.`,
      "El generador avanza cuando hay que expulsar una página.", "El resto de dividir x entre el número de marcos da el índice de la víctima."],
  };
  return reglasPorAlgoritmo[id];
}

function recalcular() {
  pausar();
  const err = leerEntradas();
  mostrarError(err);
  if (err) return;
  estado.paso = -1;
  estado.detalle = -1;
  if (!$("#vista-comparar").hidden) {
    estado.traza = null;
    dibujarComparacion();
    return;
  }
  estado.traza = ejecutar(estado.algoritmo, estado.refs, estado.ops, estado.marcos);
  dibujarMatriz();
  if (estado.traza) {
    $("#t-regla").textContent = `Regla de ${estado.traza.nombre}`;
    $("#regla").innerHTML = reglas(estado.traza).map((linea) => `<li>${esc(linea)}</li>`).join("");
  }
  actualizarPaso();
}

function dibujarMatriz() {
  const t = estado.traza, tabla = $("#matriz");
  if (!t) { tabla.innerHTML = ""; return; }
  const n = t.pasos.length;
  let html = "<thead><tr><th scope=\"row\">Paso</th>";
  for (let i = 0; i < n; i++) html += `<th scope="col" data-c="${i}">${nombrePaso(i + 1)}</th>`;
  html += "</tr></thead><tbody>";
  html += "<tr><th scope=\"row\">Ref</th>" + t.pasos.map((p, i) => `<td data-c="${i}"><strong>${p.pagina}</strong></td>`).join("") + "</tr>";
  html += "<tr><th scope=\"row\">Op</th>" + t.pasos.map((p, i) =>
    `<td data-c="${i}" class="op ${p.w ? "w" : ""}"><button type="button" aria-label="${nombrePaso(i + 1)}, ${p.w ? "escritura, cambiar a lectura" : "lectura, cambiar a escritura"}" title="Cambiar lectura/escritura">${op(p.w)}</button></td>`).join("") + "</tr>";
  for (let k = 0; k < t.marcos; k++) {
    html += `<tr><th scope="row">M${k + 1}</th>` + t.pasos.map((p, i) =>
      `<td data-c="${i}" data-k="${k}" class="celda"></td>`).join("") + "</tr>";
  }
  html += "<tr><th scope=\"row\">Res</th>" + t.pasos.map((p, i) => `<td data-c="${i}" class="res"></td>`).join("") + "</tr>";
  html += "<tr><th scope=\"row\">Sale</th>" + t.pasos.map((p, i) => `<td data-c="${i}" class="sale"></td>`).join("") + "</tr>";
  html += "</tbody>";
  tabla.innerHTML = html;

  tabla.querySelectorAll("td.op").forEach((td) => td.addEventListener("click", () => {
    const i = Number(td.dataset.c);
    const recuperarFoco = td.contains(document.activeElement);
    estado.ops[i] = estado.ops[i] ? 0 : 1;
    const pasoAnterior = estado.paso;
    escribirEntradas(estado.refs, estado.ops);
    recalcular();
    irA(pasoAnterior);
    if (recuperarFoco) $(`#matriz td.op[data-c="${i}"] button`).focus({ preventScroll: true });
  }));
}

function estadoInicial(t) {
  const primero = t.pasos[0];
  return {
    marcos: Array.from({ length: t.marcos }, () => ({
      pagina: NO_APLICA,
      ...Object.fromEntries(CAMPOS_ESTADO.map((clave) => [clave, NO_APLICA])),
    })),
    puntero: primero.eventos.find((e) => e.ptrAntes >= 0)?.ptrAntes ?? primero.puntero,
    escrituras: 0,
  };
}

// Cada evento indica hasta qué condición llegó el motor en este marco.
function filaRecorrido(e, c, indice) {
  const sinEvaluar = "no se evalúa";
  const bit = (v) => v === 1 ? "Sí (1)" : "No (0)";
  const fila = { indice, marco: nombreMarco(e.marco), pagina: e.pagina };
  const respuestaR = bit(c.antes.r);
  switch (e.tipo) {
    case EVENTO.SEGUNDA_OPORTUNIDAD:
      return { ...fila, pruebas: [respuestaR, sinEvaluar, sinEvaluar],
        accion: `R → ${e.rDespues}, TUU → ${nombrePaso(e.tDespues)}, avanza` };
    case EVENTO.EN_VENTANA:
      return { ...fila, pruebas: [respuestaR, `No: ${c.t} − ${c.antes.tiempo} = ${e.valor} ≤ ${e.limite}`, sinEvaluar],
        accion: "Dentro de la ventana, avanza" };
    case EVENTO.ESCRITURA_PROGRAMADA:
      return { ...fila, pruebas: [respuestaR, `Sí: ${c.t} − ${c.antes.tiempo} = ${e.valor} > ${e.limite}`, bit(c.antes.m)],
        accion: `Programa escritura, M → ${e.mDespues}, avanza` };
    case EVENTO.REVISADO:
      return { ...fila, respaldo: par(e), accion: "No cumple" };
    case EVENTO.VICTIMA:
      if (e.valor === VIEJA_LIMPIA)
        return { ...fila, pruebas: [respuestaR, `Sí: ${c.t} − ${c.antes.tiempo} = ${e.limite} > ${c.wsclockTau}`, bit(c.antes.m)],
          accion: "Víctima: vieja y limpia" };
      return { ...fila, respaldo: par(e), accion: e.valor === RESPALDO_PUNTERO ? "Víctima bajo la manecilla" : "Víctima" };
  }
}

function reconstruir(t, i, j) {
  const previo = t.pasos[i - 1] ?? estadoInicial(t);
  const p = t.pasos[i];
  const actual = { marcos: previo.marcos.map((m) => ({ ...m })),
    puntero: previo.puntero, escrituras: previo.escrituras, cargado: -1, acierto: -1, victima: -1 };
  if (!p) return actual;
  const textos = [], recorrido = [];
  const contexto = { ...t.parametros, id: t.id, t: i + 1, w: p.w, eventos: p.eventos };
  let foto, razon;
  let antes, punteroAntes, parBuscado;
  for (const e of p.eventos) {
    const m = actual.marcos[e.marco];
    antes = m && { ...m };
    punteroAntes = e.ptrAntes >= 0 ? e.ptrAntes : actual.puntero;
    if (e.tipo === EVENTO.PASADA) parBuscado = e.limite === 1 ? "(0, 0)" : "(0, 1)";
    const datos = { ...contexto, antes, puntero: punteroAntes, parBuscado };
    if (e.tipo === EVENTO.VICTIMA) {
      razon = motivo(e, datos);
      datos.razon = razon;
    }
    if (t.id === ALG.WSCLOCK && p.victima >= 0 && m) {
      const fila = filaRecorrido(e, datos, textos.length);
      if (fila) recorrido.push(fila);
    }
    textos.push(REDACTORES[e.tipo](e, datos));
    actual.antes = antes;
    actual.punteroAntes = punteroAntes;
    if (e.ptrDespues >= 0) actual.puntero = e.ptrDespues;
    if (e.tipo === EVENTO.VICTIMA) actual.victima = e.pagina;
    if (e.tipo === EVENTO.ESCRITURA_PROGRAMADA || e.tipo === EVENTO.ESCRITURA_SALIDA)
      actual.escrituras++;
    if (m && e.tipo === EVENTO.CARGA) {
      actual.cargado = e.marco;
      // Llegada y próximo uso no tienen un campo «después» en CARGA.
      Object.assign(m, { pagina: e.pagina, llegada: p.marcos[e.marco].llegada,
        proximo: p.marcos[e.marco].proximo });
      if (t.id === ALG.AGING)
        m.registro = p.eventos.find((tic) => tic.tipo === EVENTO.TIC_AGING && tic.marco === e.marco).valor;
    }
    if (m && e.tipo === EVENTO.ACIERTO) {
      actual.acierto = e.marco;
      m.proximo = p.marcos[e.marco].proximo;
    }
    if (m) {
      if (e.rDespues >= 0) m.r = e.rDespues;
      if (e.mDespues >= 0) m.m = e.mDespues;
      if (e.tDespues >= 0) m.tiempo = e.tDespues;
      if (e.tipo === EVENTO.TIC_AGING) m.registro = e.limite;
      if (e.tipo === EVENTO.COMPARA && t.id === ALG.OPT) m.proximo = e.valor;
      if ((e.tipo === EVENTO.ACIERTO || e.tipo === EVENTO.CARGA) && e.valor >= 0)
        m.frecuencia = e.valor;
    }
    if (textos.length === j + 1)
      foto = { ...actual, evento: e, marcos: actual.marcos.map((marco) => ({ ...marco })) };
  }
  foto ??= actual;
  foto.textos = textos;
  foto.recorrido = recorrido;
  foto.razon = razon;
  if (j === p.eventos.length - 1) {
    foto.marcos = p.marcos;
    foto.puntero = p.puntero;
    foto.escrituras = p.escrituras;
  }
  return foto;
}

function cambio(antes, despues, formato = String) {
  const valor = esc(formato(despues));
  return antes == null || antes === despues ? valor :
    `<mark>${esc(antes < 0 ? "—" : formato(antes))} → ${valor}</mark>`;
}

function dibujarMemoria(t, foto) {
  const revisado = foto.evento?.marco;
  const campos = [
    ["r", "R"], ["m", "M"], ["tiempo", tiempo(t.id), nombrePaso],
    ["frecuencia", "Frecuencia"], ["llegada", "Llegada", nombrePaso],
    ["registro", "Registro", (v) => binario(v, t.parametros.bits)], ["proximo", "Próximo uso", proximo],
  ];
  $("#memoria").innerHTML = foto.marcos.map((m, k) => {
    const antes = k === revisado ? foto.antes : null;
    const datos = campos.filter(([clave]) => m[clave] >= 0).map(([clave, rotulo, formato]) =>
      `<div><dt>${esc(rotulo)}</dt><dd>${cambio(antes?.[clave], m[clave], formato)}</dd></div>`);
    if (usaTuu(t.id) && m.tiempo >= 0) {
      const tActual = estado.paso + 1;
      const edadAntes = antes?.tiempo >= 0 ? tActual - antes.tiempo : antes?.tiempo;
      datos.push(`<div><dt>Edad</dt><dd>${tActual} − ${m.tiempo} = ${cambio(edadAntes, tActual - m.tiempo)}</dd></div>`);
    }
    return `<article class="marco${k === revisado ? " revisado" : ""}">
      <h4>${nombreMarco(k)}${k === revisado ? " · en detalle" : ""}</h4>
      <p class="pagina-marco">${m.pagina < 0 ? "Vacío" : cambio(antes?.pagina, m.pagina)}</p>
      ${datos.length ? `<dl>${datos.join("")}</dl>` : ""}
    </article>`;
  }).join("");
  const reloj = $("#reloj");
  reloj.hidden = !esReloj(t.id);
  if (!reloj.hidden) dibujarReloj(reloj, foto);
}

function dibujarReloj(reloj, foto) {
  const centro = 150, radio = 113;
  const posiciones = foto.marcos.map((_, k) => {
    const a = k * 2 * Math.PI / foto.marcos.length - Math.PI / 2;
    return { x: centro + radio * Math.cos(a), y: centro + radio * Math.sin(a) };
  });
  const puntero = posiciones[foto.puntero];
  const marcos = foto.marcos.map((m, k) => {
    const { x, y } = posiciones[k];
    return `<g transform="translate(${x} ${y})" class="${k === foto.evento?.marco ? "revisado" : ""}">
      <rect x="-32" y="-33" width="64" height="66" rx="6"/>
      <text y="-20" class="reloj-marco">${nombreMarco(k)}</text>
      <text y="-2" class="reloj-pagina">${m.pagina < 0 ? "—" : m.pagina}</text>
      <text y="10" class="reloj-rotulo">pág.</text>
      <text x="-15" y="27" class="reloj-r">R ${m.r < 0 ? "–" : m.r}</text>
      <text x="15" y="27" class="reloj-m">M ${m.m < 0 ? "–" : m.m}</text>
    </g>`;
  }).join("");
  const destino = cambio(foto.punteroAntes, foto.puntero, nombreMarco);
  reloj.innerHTML = `<svg viewBox="0 0 300 300" role="img" aria-label="Reloj de marcos. Manecilla en ${nombreMarco(foto.puntero)}">
    <defs><marker id="punta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto">
    <path d="M0 0 L10 5 L0 10z"/></marker></defs>
    <circle class="reloj-esfera" cx="${centro}" cy="${centro}" r="${radio}"/>
    ${puntero ? `<line x1="${centro}" y1="${centro}" x2="${centro + (puntero.x - centro) * .55}"
      y2="${centro + (puntero.y - centro) * .55}" marker-end="url(#punta)"/>` : ""}
    <circle class="reloj-eje" cx="${centro}" cy="${centro}" r="4"/>
    ${marcos}</svg>
    <p class="nota">Manecilla: ${destino} · <span class="reloj-r">R = referencia</span> · <span class="reloj-m">M = modificación</span></p>`;
}

function conclusion(p, razon) {
  if (!p) return "Antes de empezar. La memoria está vacía. Presiona ▶, → o ↓ para avanzar.";
  const prefijo = `${nombrePaso(estado.paso + 1)} · ${op(p.w)} · `;
  const victima = p.eventos.find((e) => e.tipo === EVENTO.VICTIMA);
  if (victima)
    return `${prefijo}Fallo. Sale la página ${victima.pagina} (${nombreMarco(victima.marco)}) porque ${razon}. Entra la página ${p.pagina}.`;
  const acierto = p.eventos.find((e) => e.tipo === EVENTO.ACIERTO);
  if (acierto) return `${prefijo}Acierto porque la página ${p.pagina} ya está en ${nombreMarco(acierto.marco)}.`;
  return `${prefijo}Fallo. Entra la página ${p.pagina} en ${nombreMarco(p.cargado)} porque el marco estaba libre.`;
}

function dibujarRecorrido(filas = []) {
  const contenedor = $("#recorrido");
  contenedor.hidden = !filas.length;
  contenedor.querySelector("tbody").innerHTML = filas.map((fila, i) => {
    const actual = fila.indice === estado.detalle;
    const pendiente = fila.indice > estado.detalle;
    const orden = fila.respaldo ? "Respaldo" : i + 1;
    const pruebas = fila.respaldo
      ? `<td colspan="3">(R, M) = ${esc(fila.respaldo)}</td>`
      : fila.pruebas.map((valor) => `<td>${esc(valor)}</td>`).join("");
    return `<tr class="${pendiente ? "pendiente" : ""}"${actual ? ' aria-current="step"' : ""}>
      <th scope="row">${esc(orden)}</th><td>${esc(fila.marco)}</td><td>${esc(fila.pagina)}</td>
      ${pruebas}<td>${esc(fila.accion)}</td></tr>`;
  }).join("");
}

function dibujarDecision(t, p, foto) {
  dibujarMemoria(t, foto);
  dibujarRecorrido(foto.recorrido);
  const frase = conclusion(p, foto.razon);
  $("#txt-explicacion").textContent = frase;
  const lista = $("#microacciones");
  const teniaFoco = lista.contains(document.activeElement);
  if (lista.paso !== p) {
    lista.paso = p;
    lista.innerHTML = (foto.textos ?? []).map((txt, i) =>
      `<li><button type="button" data-detalle="${i}">${esc(txt)}</button></li>`).join("");
  }
  const seleccionado = lista.querySelector('[aria-current="step"]');
  const siguiente = lista.querySelector(`[data-detalle="${estado.detalle}"]`);
  if (seleccionado !== siguiente) {
    seleccionado?.removeAttribute("aria-current");
    siguiente?.setAttribute("aria-current", "step");
    if (teniaFoco) (siguiente ?? $("#b-det-sig")).focus({ preventScroll: true });
    if (siguiente) {
      const li = siguiente.parentElement;
      if (li.offsetTop < lista.scrollTop) lista.scrollTop = li.offsetTop;
      else if (li.offsetTop + li.offsetHeight > lista.scrollTop + lista.clientHeight)
        lista.scrollTop = li.offsetTop + li.offsetHeight - lista.clientHeight;
    }
  }
  $("#k-detalle").textContent = p ? `${estado.detalle + 1} / ${p.eventos.length}` : "T0";
  $("#b-det-ant").disabled = !p;
  $("#b-det-sig").disabled = enUltimoDetalle();
  if (!estado.reproduciendo) {
    const txt = siguiente ? `${nombrePaso(estado.paso + 1)}, detalle ${estado.detalle + 1}. ${siguiente.textContent}` : frase;
    if ($("#anuncio-paso").textContent !== txt) $("#anuncio-paso").textContent = txt;
  }
}

function actualizarPaso() {
  const t = estado.traza;
  if (!t) return;
  const n = t.pasos.length, actual = estado.paso;
  const revelar = $("#in-revelar").checked;
  const visible = (i) => revelar || i <= actual;
  const pActual = t.pasos[actual];
  const foto = reconstruir(t, actual, estado.detalle);

  $$("#matriz [data-c]").forEach((el) => el.classList.toggle("actual", Number(el.dataset.c) === actual));
  $$("#matriz td.celda").forEach((td) => {
    const i = Number(td.dataset.c), k = Number(td.dataset.k), p = t.pasos[i];
    const v = (i === actual ? foto : p).marcos[k].pagina;
    td.textContent = v < 0 ? "–" : v;
    td.className = "celda" + (v < 0 ? " vacio" : "");
    if (!visible(i)) { td.classList.add("oculta"); return; }
    if ((i === actual ? foto.cargado : p.cargado) === k) td.classList.add("cargada");
    else if (i === actual ? foto.acierto === k : p.cargado < 0 && v === p.pagina) td.classList.add("acierto");
    td.classList.toggle("actual", i === actual);
  });
  $$("#matriz td.res").forEach((td) => {
    const i = Number(td.dataset.c), p = t.pasos[i];
    td.textContent = visible(i) ? (p.cargado < 0 ? "A" : "F") : "";
    td.className = "res " + (visible(i) ? (p.cargado < 0 ? "res-a" : "res-f") : "") + (i === actual ? " actual" : "");
  });
  $$("#matriz td.sale").forEach((td) => {
    const i = Number(td.dataset.c), p = t.pasos[i];
    const victima = i === actual ? foto.victima : p.victima;
    td.textContent = visible(i) && victima >= 0 ? victima : "";
  });

  // Indicadores acumulados hasta el paso actual
  let fallos = 0, aciertos = 0;
  for (let i = 0; i <= actual; i++) (t.pasos[i].cargado < 0) ? aciertos++ : fallos++;
  $("#k-paso").textContent = `${nombrePaso(actual + 1)} / ${nombrePaso(n)}`;
  $("#k-fallos").textContent = fallos;
  $("#k-aciertos").textContent = aciertos;
  $("#k-tasa").textContent = actual >= 0 ? `${(100 * fallos / (actual + 1)).toFixed(1)} %` : "—";
  $("#k-escr").textContent = foto.escrituras;
  dibujarDecision(t, pActual, foto);

  $("#b-ant").disabled = $("#b-inicio").disabled = actual < 0;
  $("#b-sig").disabled = $("#b-fin").disabled = enUltimoDetalle();
  const celdaActual = document.querySelector(`#matriz thead th[data-c="${actual}"]`);
  if (celdaActual) {
    const scroll = $("#matriz-scroll");
    const celda = celdaActual.getBoundingClientRect(), ventana = scroll.getBoundingClientRect();
    scroll.scrollLeft += celda.left + celda.width / 2 - ventana.left - ventana.width / 2;
  }
}

function irA(paso, detalle = Infinity) {
  if (!estado.traza) return;
  estado.paso = Math.max(-1, Math.min(paso, estado.traza.pasos.length - 1));
  const eventos = estado.traza.pasos[estado.paso]?.eventos;
  estado.detalle = eventos?.length ? Math.max(0, Math.min(detalle, eventos.length - 1)) : -1;
  actualizarPaso();
}

function enUltimoDetalle() {
  const pasos = estado.traza?.pasos;
  return pasos && estado.paso === pasos.length - 1 && estado.detalle === pasos.at(-1).eventos.length - 1;
}

function moverDetalle(direccion) {
  if (!estado.traza) return;
  const p = estado.traza.pasos[estado.paso];
  const j = estado.detalle + direccion;
  if (p && j >= 0 && j < p.eventos.length) irA(estado.paso, j);
  else if (direccion > 0 && !enUltimoDetalle()) irA(estado.paso + 1, 0);
  else if (direccion < 0 && p) irA(estado.paso - 1);
}

function retardo() { return 1100 - 100 * Number($("#in-velocidad").value); }

function reproducir() {
  if (!estado.traza) return;
  const porDetalle = $("#in-reproducir-detalle").checked;
  if (enUltimoDetalle()) irA(-1);
  estado.reproduciendo = true;
  $("#anuncio-paso").textContent = "";
  $("#b-play").textContent = "⏸ Pausa";
  const tic = () => {
    if (!estado.reproduciendo) return;
    if (enUltimoDetalle()) { pausar(); actualizarPaso(); return; }
    if (porDetalle) moverDetalle(1);
    else irA(estado.paso + 1);
    estado.temporizador = setTimeout(tic, retardo());
  };
  tic();
}

function pausar() {
  estado.reproduciendo = false;
  clearTimeout(estado.temporizador);
  $("#b-play").textContent = "▶ Reproducir";
}

/* ------------------------------------------------------------------ */
/* Vista comparar                                                      */
/* ------------------------------------------------------------------ */
function todos(marcos) {
  const res = [];
  for (let id = 1; id <= motor.numAlgoritmos(); id++) {
    const r = ejecutar(id, estado.refs, estado.ops, marcos, false);
    if (r) res.push(r);
  }
  return res;
}

function dibujarComparacion() {
  if (!estado.refs.length) return;
  const res = todos(estado.marcos);
  const n = estado.refs.length;

  // Gráfico de barras horizontales (SVG), ordenado de menos a más fallos
  const orden = [...res].sort((a, b) => a.fallos - b.fallos || a.id - b.id);
  const W = 560, filaH = 26, izq = 130, der = 70, top = 8;
  const H = top + orden.length * filaH + 24;
  const escala = (v) => izq + (W - izq - der) * v / n;
  let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
  for (let v = 0; v <= n; v += Math.max(1, Math.ceil(n / 6))) {
    svg += `<line x1="${escala(v)}" x2="${escala(v)}" y1="${top}" y2="${H - 20}"/>`;
    svg += `<text class="eje" x="${escala(v)}" y="${H - 6}" text-anchor="middle">${v}</text>`;
  }
  orden.forEach((r, i) => {
    const y = top + i * filaH + 4;
    const opt = r.id === 2 ? " opt" : "";
    svg += `<text x="${izq - 8}" y="${y + 13}" text-anchor="end">${esc(r.nombre)}</text>`;
    svg += `<rect class="barra${opt}" data-id="${r.id}" x="${izq}" y="${y}" width="${Math.max(1, escala(r.fallos) - izq)}" height="18" rx="3">` +
           `<title>${esc(r.nombre)}: ${r.fallos} fallos de ${n} (${(100 * r.fallos / n).toFixed(1)} %), ${r.escrituras} escrituras</title></rect>`;
    svg += `<text x="${escala(r.fallos) + 6}" y="${y + 13}">${r.fallos}</text>`;
  });
  svg += "</svg>";
  $("#grafico").innerHTML = svg;
  $$("#grafico .barra").forEach((b) => b.addEventListener("click", () => verAlgoritmo(Number(b.dataset.id))));

  // Tabla comparativa ordenable
  const { col, asc } = estado.orden;
  const valor = (r) => ({ id: r.id, nombre: r.nombre, fallos: r.fallos, aciertos: r.aciertos,
                          tasa: r.fallos / n, escr: r.escrituras })[col];
  const filas = [...res].sort((a, b) => {
    const x = valor(a), y = valor(b);
    const c = typeof x === "string" ? x.localeCompare(y) : x - y;
    return (asc ? c : -c) || a.id - b.id;
  });
  $("#tabla-comp tbody").innerHTML = filas.map((r) =>
    `<tr data-id="${r.id}"><td>${r.id}</td><td>${esc(r.nombre)}</td><td class="num">${r.fallos}</td>` +
    `<td class="num">${r.aciertos}</td><td class="num">${(100 * r.fallos / n).toFixed(2)} %</td>` +
    `<td class="num">${r.escrituras}</td></tr>`).join("");
  $$("#tabla-comp tbody tr").forEach((tr) => tr.addEventListener("click", () => verAlgoritmo(Number(tr.dataset.id))));
  $$("#tabla-comp th").forEach((th) => {
    const base = th.textContent.replace(/ [▲▼]$/, "");
    th.textContent = base + (th.dataset.col === col ? (asc ? " ▲" : " ▼") : "");
  });

  // Belády: m frente a m + 1 marcos
  const m = estado.marcos, m1 = m + 1;
  $("#txt-m").textContent = m; $("#txt-m1").textContent = m1;
  $("#th-m").textContent = `${m} marcos`; $("#th-m1").textContent = `${m1} marcos`;
  if (m1 > MAX_MARCOS) {
    $("#tabla-belady tbody").innerHTML = `<tr><td colspan="4">El máximo es ${MAX_MARCOS} marcos: elige menos marcos para comparar.</td></tr>`;
    return;
  }
  const res1 = todos(m1);
  $("#tabla-belady tbody").innerHTML = res.map((r, i) => {
    const a = r.fallos, b = res1[i].fallos;
    const txt = b > a ? `<span class="anomalia">▲ anomalía: ${b - a} fallo(s) más</span>`
              : b < a ? `mejora: ${a - b} fallo(s) menos` : "sin cambio";
    return `<tr><td>${esc(r.nombre)}</td><td class="num">${a}</td><td class="num">${b}</td><td>${txt}</td></tr>`;
  }).join("");
}

function verAlgoritmo(id) {
  $("#in-algoritmo").value = String(id);
  estado.traza = null;
  mostrarPestana("paso");
}

function mostrarPestana(cual) {
  const paso = cual === "paso";
  $("#vista-paso").hidden = !paso;
  $("#vista-comparar").hidden = paso;
  $("#tab-paso").setAttribute("aria-selected", String(paso));
  $("#tab-comparar").setAttribute("aria-selected", String(!paso));
  if (!paso) { pausar(); dibujarComparacion(); }
  else if (!estado.traza) recalcular();
}

/* ------------------------------------------------------------------ */
/* Inicio                                                              */
/* ------------------------------------------------------------------ */
function iniciar() {
  $("#max-refs").textContent = MAX_REFS;
  $("#in-marcos").innerHTML = Array.from({ length: MAX_MARCOS }, (_, i) =>
    `<option value="${i + 1}">${i + 1}</option>`).join("");
  let opciones = "";
  for (let id = 1; id <= motor.numAlgoritmos(); id++)
    opciones += `<option value="${id}">${id}. ${esc(motor.nombre(id))}</option>`;
  $("#in-algoritmo").innerHTML = opciones;

  $$("[data-preset]").forEach((b) => b.addEventListener("click", () => cargarPreset(b.dataset.preset)));
  ["#in-cadena", "#in-ops"].forEach((s) => $(s).addEventListener("change", recalcular));
  ["#in-marcos", "#in-algoritmo"].forEach((s) => $(s).addEventListener("change", recalcular));
  $("#in-revelar").addEventListener("change", actualizarPaso);

  $("#b-inicio").addEventListener("click", () => { pausar(); irA(-1); });
  $("#b-ant").addEventListener("click", () => { pausar(); irA(estado.paso - 1); });
  $("#b-sig").addEventListener("click", () => { pausar(); irA(estado.paso + 1); });
  $("#b-fin").addEventListener("click", () => { pausar(); irA(Infinity); });
  $("#b-det-ant").addEventListener("click", () => { pausar(); moverDetalle(-1); });
  $("#b-det-sig").addEventListener("click", () => { pausar(); moverDetalle(1); });
  $("#microacciones").addEventListener("click", (e) => {
    const boton = e.target.closest("[data-detalle]");
    if (boton) { pausar(); irA(estado.paso, Number(boton.dataset.detalle)); }
  });
  const alternarReproduccion = () => {
    if (estado.reproduciendo) { pausar(); actualizarPaso(); }
    else reproducir();
  };
  $("#b-play").addEventListener("click", alternarReproduccion);
  $("#tab-paso").addEventListener("click", () => mostrarPestana("paso"));
  $("#tab-comparar").addEventListener("click", () => mostrarPestana("comparar"));
  $$("#tabla-comp th").forEach((th) => th.addEventListener("click", () => {
    const col = th.dataset.col;
    estado.orden = { col, asc: estado.orden.col === col ? !estado.orden.asc : true };
    dibujarComparacion();
  }));

  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input, select, textarea") || $("#vista-paso").hidden || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowRight") { pausar(); irA(estado.paso + 1); }
    else if (e.key === "ArrowLeft") { pausar(); irA(estado.paso - 1); }
    else if (e.key === "ArrowUp") { pausar(); moverDetalle(-1); }
    else if (e.key === "ArrowDown") { pausar(); moverDetalle(1); }
    else if (e.key === "Home") { pausar(); irA(-1); }
    else if (e.key === "End") { pausar(); irA(Infinity); }
    else if (e.key === " " && !e.target.closest("button, summary")) alternarReproduccion();
    else return;
    e.preventDefault();
  });

  cargarPreset("oficial");
  aplicarUrl();
}

/* Estado inicial desde la URL, p. ej. ?preset=belady&marcos=4&alg=4&paso=18&vista=comparar
   (útil para compartir un enlace a un paso concreto o para capturas del informe). */
function aplicarUrl() {
  const q = new URLSearchParams(location.search);
  if (q.get("tema") === "claro") document.documentElement.dataset.theme = "light";
  if (q.get("tema") === "oscuro") document.documentElement.dataset.theme = "dark";
  if (q.has("preset")) cargarPreset(q.get("preset"));
  if (q.has("marcos")) $("#in-marcos").value = q.get("marcos");
  if (q.has("alg")) $("#in-algoritmo").value = q.get("alg");
  if (q.has("marcos") || q.has("alg")) recalcular();
  if (q.get("revelar") === "1") $("#in-revelar").checked = true;
  const paso = Number(q.get("paso"));
  const detalle = Number(q.get("detalle"));
  if (Number.isInteger(paso))
    irA(paso - 1, detalle > 0 && Number.isInteger(detalle) ? detalle - 1 : Infinity);
  if (q.get("vista") === "comparar") mostrarPestana("comparar");
}

/* Tema claro/oscuro: por defecto sigue al sistema; el botón lo fija (se recuerda si se puede) */
(function tema() {
  const raiz = document.documentElement;
  try { const t = localStorage.getItem("tema"); if (t) raiz.dataset.theme = t; } catch (e) { /* sin almacenamiento */ }
  $("#b-tema").addEventListener("click", () => {
    const oscuro = raiz.dataset.theme ? raiz.dataset.theme === "dark"
                                      : matchMedia("(prefers-color-scheme: dark)").matches;
    raiz.dataset.theme = oscuro ? "light" : "dark";
    try { localStorage.setItem("tema", raiz.dataset.theme); } catch (e) { /* sin almacenamiento */ }
  });
})();

cargarMotor();
