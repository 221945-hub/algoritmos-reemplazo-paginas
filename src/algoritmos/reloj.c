/*
 * reloj.c - Algoritmo 4: Reloj / Segunda Oportunidad (Clock)
 * Responsable: Integrante 2 (Haider Carpio)
 *
 * Idea: FIFO circular con bit de referencia R. El puntero (manecilla)
 * recorre los marcos: si R = 1 se le da una "segunda oportunidad"
 * (R = 0 y avanza); si R = 0, esa página es la víctima.
 * Al cargar o en un acierto: R = 1. Tras reemplazar, el puntero avanza.
 * El puntero empieza en M1 y no se mueve mientras se llenan marcos libres.
 *
 * Variables auxiliares: bits R de cada marco y posición del puntero.
 */
#include "../algoritmos.h"

void simular_reloj(const Config *cfg, Resultado *r)
{
    int marcos[MAX_MARCOS];
    int bit_r[MAX_MARCOS] = {0};
    int puntero = 0;
    char buf[AUX_LEN];

    resultado_iniciar(r, "Reloj (Clock)", cfg);
    marcos_vaciar(marcos, cfg->marcos);

    for (int i = 0; i < cfg->n; i++) {
        int pagina = cfg->refs[i];
        int idx = buscar_pagina(marcos, cfg->marcos, pagina);
        int marco, victima = -1, segundas = 0;
        int ptr_antes = -1;
        r->pasos[i].puntero = puntero;

        if (idx >= 0) {
            registrar_acierto(r, cfg, i, idx, bit_r[idx], 1, -1, -1, -1);
            bit_r[idx] = 1;
            guardar_estado(r, i, marcos, ESTADO_R, bit_r, 0);
            registrar_paso(r, cfg, i, marcos, -1, -1, "R=%s ptr=M%d",
                           fmt_arreglo(buf, sizeof buf, bit_r, cfg->marcos), puntero + 1);
            continue;
        }

        marco = buscar_libre(marcos, cfg->marcos);
        if (marco < 0) {
            while (bit_r[puntero] == 1) {       /* segunda oportunidad */
                Evento e = evento_nuevo(EV_SEGUNDA_OPORTUNIDAD, puntero, marcos[puntero]);
                e.r_antes = bit_r[puntero];
                e.ptr_antes = puntero;
                bit_r[puntero] = 0;
                e.r_despues = 0;
                puntero = (puntero + 1) % cfg->marcos;
                e.ptr_despues = puntero;
                agregar_evento(&r->pasos[i], e);
                segundas++;
            }
            marco = puntero;
            victima = marcos[marco];
            registrar_victima(&r->pasos[i], evento_marco(r, EV_VICTIMA, marco, marcos[marco], bit_r[marco], -1),
                              MOTIVO_R_CERO, -1, 0);
            ptr_antes = puntero;
            puntero = (puntero + 1) % cfg->marcos;
        }
        registrar_carga(r, cfg, i, marco, victima, 1, -1, -1, ptr_antes,
                        victima >= 0 ? puntero : -1);
        marcos[marco] = pagina;
        bit_r[marco] = 1;
        guardar_estado(r, i, marcos, ESTADO_R, bit_r, 0);

        if (victima >= 0)
            registrar_paso(r, cfg, i, marcos, marco, victima, "R=%s ptr=M%d (2das oport.: %d)",
                           fmt_arreglo(buf, sizeof buf, bit_r, cfg->marcos), puntero + 1, segundas);
        else
            registrar_paso(r, cfg, i, marcos, marco, victima, "R=%s ptr=M%d",
                           fmt_arreglo(buf, sizeof buf, bit_r, cfg->marcos), puntero + 1);
    }
}
